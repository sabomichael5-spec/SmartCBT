from django.db import transaction
from django.contrib.auth import get_user_model, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from accounts.models import UserProfile
from accounts.permissions import IsAdminUser
from accounts.serializers import (
    LecturerCreateSerializer,
    LecturerResponseSerializer,
    LoginSerializer,
    CSRFTokenSerializer,
    UserResponseSerializer
)

User = get_user_model()


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CSRFTokenView(APIView):
    """
    Get CSRF token for frontend authentication.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        token = get_token(request)
        return Response({'csrfToken': token})


@method_decorator(csrf_protect, name='dispatch')
class LoginView(APIView):
    """
    Email-based login endpoint.
    Authenticates using email and password, establishes Django session.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']

        # Cycle session key to prevent session fixation
        if request.session.session_key:
            request.session.cycle_key()
        else:
            request.session.save()

        # Log the user in
        login(request, user)

        # Prepare response
        response_serializer = UserResponseSerializer(user)
        return Response({
            'status': 'success',
            'message': 'Login successful.',
            'user': response_serializer.data
        }, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    Logout endpoint - destroys session.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({
            'status': 'success',
            'message': 'Logged out successfully.'
        }, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """
    Get current authenticated user information.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        response_serializer = UserResponseSerializer(request.user)
        return Response({
            'status': 'success',
            'user': response_serializer.data
        }, status=status.HTTP_200_OK)


class LecturerCreateView(APIView):
    """
    API endpoint for ADMIN users to create LECTURER accounts.
    Only authenticated ADMIN users from the same institution can create lecturers.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request):
        serializer = LecturerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        admin_profile = request.user.profile
        admin_institution = admin_profile.institution

        try:
            with transaction.atomic():
                # Create Django User
                user = User.objects.create_user(
                    username=validated_data['username'],
                    email=validated_data['email'],
                    password=validated_data['password'],
                    first_name=validated_data['full_name'].split(' ')[0] if ' ' in validated_data['full_name'] else validated_data['full_name'],
                    last_name=' '.join(validated_data['full_name'].split(' ')[1:]) if ' ' in validated_data['full_name'] else '',
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )

                # Create UserProfile with LECTURER role assigned to admin's institution
                profile = UserProfile.objects.create(
                    user=user,
                    institution=admin_institution,
                    role='LECTURER'
                )

                # Prepare response
                response_serializer = LecturerResponseSerializer(user)
                return Response({
                    'status': 'success',
                    'message': 'Lecturer account created successfully.',
                    'lecturer': response_serializer.data
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            # Transaction will automatically rollback on exception
            return Response({
                'status': 'error',
                'message': 'Failed to create lecturer account.',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)