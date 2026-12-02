from rest_framework import permissions
from .models import Question
from .import_models import ImportBatch


class IsQuestionOwner(permissions.BasePermission):
    """
    Custom permission to only allow lecturers to access their own questions.
    Admins can access all questions in their institution.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin can access all questions in their institution
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN'):
            if hasattr(request.user, 'profile'):
                return obj.institution == request.user.profile.institution
            return True
        # Lecturer can only access their own questions
        return obj.lecturer == request.user


class CanManageQuestion(permissions.BasePermission):
    """
    Permission for question management operations.
    Lecturers can create/update/delete their own questions.
    Admins can manage all questions in their institution.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin can manage all questions in their institution
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN'):
            if hasattr(request.user, 'profile'):
                return obj.institution == request.user.profile.institution
            return True
        # Lecturer can only manage their own questions
        return obj.lecturer == request.user


class IsImportBatchOwner(permissions.BasePermission):
    """
    Permission for import batch operations.
    Only the lecturer who created the import batch can access it.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return obj.lecturer == request.user


class IsSubjectLecturer(permissions.BasePermission):
    """
    Permission to check if the user is the lecturer of the subject.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        # For list views, we check in has_object_permission or in the view logic
        return True

    def has_object_permission(self, request, view, obj):
        # obj is a Subject
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN'):
            if hasattr(request.user, 'profile'):
                return obj.institution == request.user.profile.institution
            return True
        return obj.lecturer == request.user