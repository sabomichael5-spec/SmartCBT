from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """
    Permission class that only allows users with ADMIN role in their UserProfile.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Check if user has a profile with ADMIN role
        if not hasattr(request.user, 'profile'):
            return False

        return request.user.profile.role == 'ADMIN'


class IsSameInstitution(permissions.BasePermission):
    """
    Permission class that ensures users can only access resources
    within their own institution.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not hasattr(request.user, 'profile'):
            return False

        return True

    def has_object_permission(self, request, view, obj):
        # For User objects, check if they belong to the same institution
        if isinstance(obj, User):
            return hasattr(obj, 'profile') and obj.profile.institution_id == request.user.profile.institution_id

        # For objects with institution FK
        if hasattr(obj, 'institution_id'):
            return obj.institution_id == request.user.profile.institution_id

        return False