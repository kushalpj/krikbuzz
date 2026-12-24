"""Signup, login, logout and profile."""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import CustomUser


class AuthThrottle(AnonRateThrottle):
    scope = "auth"  # 20 attempts per minute from one address


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    name = serializers.CharField(min_length=2, max_length=60)

    def validate_email(self, value):
        if CustomUser.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already registered.")
        return value.lower()

    def validate(self, data):
        try:
            validate_password(data["password"], CustomUser(email=data["email"], name=data["name"]))
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages})
        return data


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)


def user_data(user):
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}


def token_response(user, status=200):
    refresh = RefreshToken.for_user(user)
    return Response(
        {"token": str(refresh.access_token), "access": str(refresh.access_token), "refresh": str(refresh), "user": user_data(user)},
        status=status,
    )


class SignupView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        form = SignupSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            # The role is NOT read from the request, so nobody can sign up as admin.
            user = CustomUser.objects.create_user(**form.validated_data)
        except IntegrityError:
            return Response({"detail": "This email is already registered."}, status=400)
        return token_response(user, status=201)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        form = LoginSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = authenticate(
            email=form.validated_data["email"].lower(), password=form.validated_data["password"]
        )
        if user is None:
            return Response({"detail": "Wrong email or password."}, status=401)
        return token_response(user)


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        try:
            RefreshToken(request.data.get("refresh", "")).blacklist()
        except TokenError:
            return Response({"detail": "Invalid token."}, status=400)
        return Response(status=204)


class ProfileView(APIView):
    def get(self, request):
        return Response(user_data(request.user))
