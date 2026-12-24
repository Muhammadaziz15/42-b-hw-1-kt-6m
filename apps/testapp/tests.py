from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class AuthenticationAndPermissionsTests(APITestCase):
    def test_register_and_jwt_create(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "username": "student",
                "email": "student@example.com",
                "password": "StrongPass123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        login = self.client.post(
            "/api/v1/auth/jwt/create/",
            {"username": "student", "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_only_teacher_can_create_lesson(self):
        student = User.objects.create_user(
            username="student",
            email="student@example.com",
            password="StrongPass123",
            role="student",
        )
        teacher = User.objects.create_user(
            username="teacher",
            email="teacher@example.com",
            password="StrongPass123",
            role="teacher",
        )

        self.client.force_authenticate(student)
        denied = self.client.post(
            "/api/v1/lessons/",
            {"title": "Denied", "description": "No"},
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(teacher)
        allowed = self.client.post(
            "/api/v1/lessons/",
            {"title": "Python", "description": "Django"},
            format="json",
        )
        self.assertEqual(allowed.status_code, status.HTTP_201_CREATED)
