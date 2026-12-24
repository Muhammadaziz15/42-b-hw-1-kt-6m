import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Lesson
from .permissions import IsTeacherOrReadOnly
from .serializers import LessonSerializer, RegisterSerializer, UserSerializer


User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = (AllowAny,)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class GoogleAuthView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        code = request.data.get("code")
        access_token = request.data.get("access_token")
        id_token = request.data.get("id_token")

        if code:
            client_id = getattr(settings, "GOOGLE_CLIENT_ID", "")
            client_secret = getattr(settings, "GOOGLE_CLIENT_SECRET", "")
            redirect_uri = getattr(settings, "GOOGLE_REDIRECT_URI", "")
            if not all((client_id, client_secret)):
                return Response(
                    {"detail": "Настройки Google OAuth не настроены."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            try:
                body = urlencode(
                    {
                        "code": code,
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "redirect_uri": redirect_uri,
                        "grant_type": "authorization_code",
                    }
                ).encode()
                token_request = Request(
                    "https://oauth2.googleapis.com/token",
                    data=body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    method="POST",
                )
                with urlopen(token_request, timeout=10) as response:
                    access_token = json.loads(response.read().decode())["access_token"]
            except Exception:
                return Response(
                    {"detail": "Недействительный код авторизации Google."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            if id_token:
                tokeninfo_url = "https://oauth2.googleapis.com/tokeninfo?" + urlencode(
                    {"id_token": id_token}
                )
                with urlopen(tokeninfo_url, timeout=10) as response:
                    profile = json.loads(response.read().decode())
            elif access_token:
                userinfo_request = Request(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                with urlopen(userinfo_request, timeout=10) as response:
                    profile = json.loads(response.read().decode())
            else:
                return Response(
                    {"detail": "Необходимо указать access_token, id_token или code Google."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception:
            return Response(
                {"detail": "Недействительный токен Google."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = profile.get("email")
        if not email:
            return Response(
                {"detail": "Аккаунт Google не предоставляет адрес электронной почты."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = email.lower()
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "username": email,
                "first_name": profile.get("given_name", ""),
                "last_name": profile.get("family_name", ""),
            },
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.select_related("teacher").all()
    serializer_class = LessonSerializer
    permission_classes = (IsTeacherOrReadOnly,)

    def perform_create(self, serializer):
        serializer.save(teacher=self.request.user)
