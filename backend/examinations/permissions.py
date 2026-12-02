from rest_framework.permissions import BasePermission
from .models import Examination, ExaminationAttempt


class IsExaminationOwner(BasePermission):
    """
    Allows access only to examination owner (lecturer) or institution admin.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Examination):
            examination = obj
        elif isinstance(obj, ExaminationAttempt):
            examination = obj.examination
        elif hasattr(obj, 'examination'):
            examination = obj.examination
        else:
            return False

        user = request.user
        if user.is_superuser:
            return True

        if hasattr(user, 'profile'):
            if user.profile.role == 'ADMIN':
                return examination.institution == user.profile.institution
            elif user.profile.role == 'LECTURER':
                return examination.lecturer == user

        return False


class CanManageExamination(BasePermission):
    """
    LECTURER can manage their own examinations.
    ADMIN can manage all examinations in their institution.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated and hasattr(request.user, 'profile')

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Examination):
            examination = obj
        else:
            examination = obj.examination if hasattr(obj, 'examination') else None

        if not examination:
            return False

        user = request.user
        if user.is_superuser:
            return True

        if hasattr(user, 'profile'):
            if user.profile.role == 'ADMIN':
                return examination.institution == user.profile.institution
            elif user.profile.role == 'LECTURER':
                return examination.lecturer == user

        return False


class CanAccessExamination(BasePermission):
    """
    Students can access examinations they are eligible for.
    Lecturers/Admins can access their examinations.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Examination):
            examination = obj
        elif isinstance(obj, ExaminationAttempt):
            examination = obj.examination
        else:
            examination = getattr(obj, 'examination', None)

        if not examination:
            return False

        user = request.user

        # Admin/Lecturer access
        if hasattr(user, 'profile'):
            if user.profile.role == 'ADMIN':
                return examination.institution == user.profile.institution
            elif user.profile.role == 'LECTURER':
                return examination.lecturer == user

        # Student access - check candidate access
        if hasattr(user, 'student_profile'):
            try:
                access = examination.candidate_accesses.get(
                    student=user.student_profile,
                    is_eligible=True
                )
                return access is not None
            except:
                return False

        return False


class IsStudentCandidate(BasePermission):
    """
    Permission for student-specific examination actions.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, ExaminationAttempt):
            return obj.student.user == request.user
        elif isinstance(obj, Answer):
            return obj.attempt.student.user == request.user
        return False