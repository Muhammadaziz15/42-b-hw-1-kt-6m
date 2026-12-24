from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import GoogleAuthView, LessonViewSet, RegisterView


router = DefaultRouter()
router.register("lessons", LessonViewSet, basename="lesson")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/jwt/create/", TokenObtainPairView.as_view(), name="jwt-create"),
    path("auth/jwt/refresh/", TokenRefreshView.as_view(), name="jwt-refresh"),
    path("auth/google/", GoogleAuthView.as_view(), name="auth-google"),
]
urlpatterns += router.urls