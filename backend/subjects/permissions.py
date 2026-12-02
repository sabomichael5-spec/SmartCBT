from rest_framework import permissions


class IsLecturerOrAdmin(permissions.BasePermission):
    """
    Permission class that only allows users with LECTURER or ADMIN role.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not hasattr(request.user, 'profile'):
            return False

        return request.user.profile.role in ['LECTURER', 'ADMIN']


class IsSubjectLecturerOrAdmin(permissions.BasePermission):
    """
    Permission class for object-level access to subjects.
    - LECTURER can only access their own subjects
    - ADMIN can access all subjects within their institution
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not hasattr(request.user, 'profile'):
            return False

        return request.user.profile.role in ['LECTURER', 'ADMIN']

    def has_object_permission(self, request, view, obj):
        user_profile = request.user.profile

        # ADMIN can access all subjects in their institution
        if user_profile.role == 'ADMIN':
            return obj.institution_id == user_profile.institution_id

        # LECTURER can only access their own subjects
        if user_profile.role == 'LECTURER':
            return obj.lecturer_id == request.user.id

        return False


class CanCreateSubject(permissions.BasePermission):
    """
    Permission class that only allows LECTURER users to create subjects.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not hasattr(request.user, 'profile'):
            return False

        return request.user.profile.role == 'LECTURER'