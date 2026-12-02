from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers
from accounts.models import UserProfile, Institution

User = get_user_model()


class LecturerCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=True)
    username = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        max_length=128,
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )
    phone = serializers.CharField(max_length=50, required=False, allow_blank=True, default='')

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except ValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        return value

    def validate_full_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Full name is required.")
        return value.strip()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        max_length=128,
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if not email or not password:
            raise serializers.ValidationError("Email and password are required.")

        # Find user by email (case-insensitive)
        users = User.objects.filter(email__iexact=email)
        if not users.exists():
            # Use generic error to avoid email enumeration
            raise serializers.ValidationError("Invalid credentials.")
        if users.count() > 1:
            # Data integrity issue - multiple accounts with same email
            raise serializers.ValidationError("Invalid credentials.")

        user = users.first()

        if not user.check_password(password):
            raise serializers.ValidationError("Invalid credentials.")

        if not user.is_active:
            raise serializers.ValidationError("Account is inactive.")

        # Check if user has a profile with valid role
        if not hasattr(user, 'profile'):
            raise serializers.ValidationError("Account not properly configured.")

        if user.profile.role not in ['ADMIN', 'LECTURER']:
            raise serializers.ValidationError("Invalid account type.")

        attrs['user'] = user
        return attrs


class CSRFTokenSerializer(serializers.Serializer):
    csrfToken = serializers.CharField()


class UserResponseSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    role = serializers.CharField(source='profile.role', read_only=True)
    institution = serializers.CharField(source='profile.institution.name', read_only=True)
    institution_id = serializers.IntegerField(source='profile.institution.id', read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'full_name', 'username', 'email', 'role', 'institution', 'institution_id', 'is_active']

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username


class LecturerResponseSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    role = serializers.CharField(source='profile.role', read_only=True)
    institution = serializers.CharField(source='profile.institution.name', read_only=True)
    institution_id = serializers.IntegerField(source='profile.institution.id', read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'full_name', 'username', 'email', 'role', 'institution', 'institution_id', 'is_active']

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username