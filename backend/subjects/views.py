from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminUser, IsSameInstitution
from subjects.models import Subject
from subjects.serializers import (
    SubjectSerializer,
    SubjectCreateSerializer,
    SubjectUpdateSerializer
)
from subjects.permissions import IsLecturerOrAdmin, IsSubjectLecturerOrAdmin, CanCreateSubject


class SubjectListCreateView(APIView):
    """
    GET /api/subjects/ - List subjects
    POST /api/subjects/ - Create subject (LECTURER only)
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin, IsSameInstitution]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), CanCreateSubject(), IsSameInstitution()]
        return [IsAuthenticated(), IsLecturerOrAdmin(), IsSameInstitution()]

    def get(self, request):
        user_profile = request.user.profile
        queryset = Subject.objects.select_related('institution', 'lecturer')

        if user_profile.role == 'ADMIN':
            # ADMIN sees all subjects in their institution
            queryset = queryset.filter(institution=user_profile.institution)
        else:
            # LECTURER sees only their own subjects
            queryset = queryset.filter(lecturer=request.user)

        # Apply filters
        code = request.query_params.get('code')
        if code:
            queryset = queryset.filter(code__icontains=code)

        faculty = request.query_params.get('faculty')
        if faculty:
            queryset = queryset.filter(faculty__icontains=faculty)

        department = request.query_params.get('department')
        if department:
            queryset = queryset.filter(department__icontains=department)

        level = request.query_params.get('level')
        if level:
            queryset = queryset.filter(level=level)

        academic_session = request.query_params.get('academic_session')
        if academic_session:
            queryset = queryset.filter(academic_session__icontains=academic_session)

        semester = request.query_params.get('semester')
        if semester:
            queryset = queryset.filter(semester=semester)

        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        lecturer_id = request.query_params.get('lecturer')
        if lecturer_id and user_profile.role == 'ADMIN':
            queryset = queryset.filter(lecturer_id=lecturer_id)

        serializer = SubjectSerializer(queryset, many=True)
        return Response({
            'status': 'success',
            'count': queryset.count(),
            'subjects': serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = SubjectCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        # Create subject with authenticated user as lecturer and their institution
        subject = Subject.objects.create(
            institution=request.user.profile.institution,
            lecturer=request.user,
            **serializer.validated_data
        )

        response_serializer = SubjectSerializer(subject)
        return Response({
            'status': 'success',
            'message': 'Subject created successfully.',
            'subject': response_serializer.data
        }, status=status.HTTP_201_CREATED)


class SubjectDetailView(APIView):
    """
    GET /api/subjects/<id>/ - Retrieve subject
    PATCH /api/subjects/<id>/ - Partial update subject
    PUT /api/subjects/<id>/ - Full update subject
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin]

    def get_object(self, pk, user):
        try:
            subject = Subject.objects.select_related('institution', 'lecturer').get(pk=pk)
            # Check object-level permissions manually to return 404 instead of 403
            user_profile = user.profile
            
            if user_profile.role == 'ADMIN':
                if subject.institution_id != user_profile.institution_id:
                    return None
            elif user_profile.role == 'LECTURER':
                if subject.lecturer_id != user.id:
                    return None
            else:
                return None
            
            return subject
        except Subject.DoesNotExist:
            return None

    def get(self, request, pk):
        subject = self.get_object(pk, request.user)
        if not subject:
            return Response({
                'status': 'error',
                'message': 'Subject not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = SubjectSerializer(subject)
        return Response({
            'status': 'success',
            'subject': serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        subject = self.get_object(pk, request.user)
        if not subject:
            return Response({
                'status': 'error',
                'message': 'Subject not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = SubjectUpdateSerializer(subject, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        response_serializer = SubjectSerializer(subject)
        return Response({
            'status': 'success',
            'message': 'Subject updated successfully.',
            'subject': response_serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk):
        subject = self.get_object(pk, request.user)
        if not subject:
            return Response({
                'status': 'error',
                'message': 'Subject not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = SubjectUpdateSerializer(subject, data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        response_serializer = SubjectSerializer(subject)
        return Response({
            'status': 'success',
            'message': 'Subject updated successfully.',
            'subject': response_serializer.data
        }, status=status.HTTP_200_OK)


class SubjectDeactivateView(APIView):
    """
    PATCH /api/subjects/<id>/deactivate/ - Deactivate subject (soft delete)
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin]

    def get_object(self, pk, user):
        try:
            subject = Subject.objects.select_related('institution', 'lecturer').get(pk=pk)
            # Check object-level permissions manually to return 404 instead of 403
            user_profile = user.profile
            
            if user_profile.role == 'ADMIN':
                if subject.institution_id != user_profile.institution_id:
                    return None
            elif user_profile.role == 'LECTURER':
                if subject.lecturer_id != user.id:
                    return None
            else:
                return None
            
            return subject
        except Subject.DoesNotExist:
            return None

    def patch(self, request, pk):
        subject = self.get_object(pk, request.user)
        if not subject:
            return Response({
                'status': 'error',
                'message': 'Subject not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        subject.is_active = False
        subject.save(update_fields=['is_active', 'updated_at'])

        serializer = SubjectSerializer(subject)
        return Response({
            'status': 'success',
            'message': 'Subject deactivated successfully.',
            'subject': serializer.data
        }, status=status.HTTP_200_OK)