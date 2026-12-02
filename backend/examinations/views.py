import uuid
from datetime import timedelta
from django.db import transaction
from django.db.models import Q, Count, Avg, Max, Min
from django.utils import timezone
from rest_framework import status, viewsets, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.exceptions import ValidationError, PermissionDenied

from .models import (
    Examination,
    ExaminationQuestion,
    CandidateAccess,
    ExaminationAttempt,
    Answer,
    ExaminationEvent,
)
from .serializers import (
    ExaminationListSerializer,
    ExaminationDetailSerializer,
    ExaminationCreateSerializer,
    ExaminationUpdateSerializer,
    ExaminationStatusSerializer,
    ExaminationAttemptSerializer,
    AnswerSerializer,
    AnswerSubmitSerializer,
    ExaminationEventSerializer,
    ExaminationStatsSerializer,
    BulkCandidateActionSerializer,
    CandidateAccessSerializer,
    ExaminationQuestionSerializer,
    ExaminationQuestionCreateSerializer,
)
from .permissions import IsExaminationOwner, CanManageExamination, CanAccessExamination, IsStudentCandidate
from subjects.models import Subject
from questions.models import Question
from students.models import Student


def log_event(examination, event_type, student=None, attempt=None, description='', metadata=None, request=None):
    """Helper to log examination events."""
    ip = None
    ua = ''
    if request:
        ip = request.META.get('REMOTE_ADDR')
        ua = request.META.get('HTTP_USER_AGENT', '')
    ExaminationEvent.objects.create(
        examination=examination,
        student=student,
        attempt=attempt,
        event_type=event_type,
        description=description,
        metadata=metadata or {},
        ip_address=ip,
        user_agent=ua
    )


class ExaminationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Examination CRUD and management.
    Lecturers manage their own examinations; Admins manage institution examinations.
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [CanManageExamination]

    def get_serializer_class(self):
        if self.action == 'list':
            return ExaminationListSerializer
        elif self.action == 'create':
            return ExaminationCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ExaminationUpdateSerializer
        return ExaminationDetailSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'ADMIN'):
            if hasattr(user, 'profile'):
                return Examination.objects.filter(institution=user.profile.institution)
            return Examination.objects.all()
        return Examination.objects.filter(lecturer=user)

    def perform_create(self, serializer):
        serializer.save()

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        # Filters
        subject_id = request.query_params.get('subject')
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)

        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        exam_date_from = request.query_params.get('exam_date_from')
        if exam_date_from:
            queryset = queryset.filter(exam_date__gte=exam_date_from)

        exam_date_to = request.query_params.get('exam_date_to')
        if exam_date_to:
            queryset = queryset.filter(exam_date__lte=exam_date_to)

        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(Q(title__icontains=search) | Q(subject__code__icontains=search))

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'], url_path='status')
    def update_status(self, request, pk=None):
        """Update examination status (draft -> active -> disabled -> completed)."""
        examination = self.get_object()
        serializer = ExaminationStatusSerializer(examination, data=request.data)
        serializer.is_valid(raise_exception=True)

        old_status = examination.status
        new_status = serializer.validated_data['status']

        with transaction.atomic():
            examination.status = new_status
            if new_status == 'active' and old_status != 'active':
                examination.activated_at = timezone.now()
            elif new_status == 'completed':
                examination.completed_at = timezone.now()
            examination.save(update_fields=['status', 'activated_at', 'completed_at', 'updated_at'])

            log_event(
                examination, 'admin_action',
                description=f'Status changed from {old_status} to {new_status}',
                metadata={'old_status': old_status, 'new_status': new_status},
                request=request
            )

        return Response(ExaminationDetailSerializer(examination, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        """Activate a draft examination."""
        examination = self.get_object()
        if examination.status != 'draft':
            return Response(
                {'detail': 'Only draft examinations can be activated.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate examination has questions and candidates
        if examination.number_of_questions == 0:
            return Response(
                {'detail': 'Cannot activate examination without questions.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if examination.candidate_accesses.filter(is_eligible=True).count() == 0:
            return Response(
                {'detail': 'Cannot activate examination without eligible candidates.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            examination.status = 'active'
            examination.activated_at = timezone.now()
            examination.save(update_fields=['status', 'activated_at', 'updated_at'])

            log_event(
                examination, 'admin_action',
                description='Examination activated',
                request=request
            )

        return Response(ExaminationDetailSerializer(examination, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='deactivate')
    def deactivate(self, request, pk=None):
        """Deactivate an active examination."""
        examination = self.get_object()
        if examination.status != 'active':
            return Response(
                {'detail': 'Only active examinations can be deactivated.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            examination.status = 'disabled'
            examination.save(update_fields=['status', 'updated_at'])

            log_event(
                examination, 'admin_action',
                description='Examination deactivated',
                request=request
            )

        return Response(ExaminationDetailSerializer(examination, context={'request': request}).data)

    @action(detail=True, methods=['get'], url_path='stats')
    def stats(self, request, pk=None):
        """Get examination statistics."""
        examination = self.get_object()

        attempts = examination.attempts.all()
        total_candidates = examination.candidate_accesses.filter(is_eligible=True).count()

        started = attempts.exclude(status='in_progress').count() + attempts.filter(status='in_progress').count()
        in_progress = attempts.filter(status='in_progress').count()
        submitted = attempts.filter(status__in=['submitted', 'graded']).count()
        graded = attempts.filter(status='graded').count()
        not_started = total_candidates - started
        interrupted = attempts.filter(status='interrupted').count()

        graded_attempts = attempts.filter(status='graded', score__isnull=False)
        avg_score = graded_attempts.aggregate(avg=Avg('score'))['avg']
        max_score = graded_attempts.aggregate(max=Max('score'))['max']
        min_score = graded_attempts.aggregate(min=Min('score'))['min']

        pass_rate = 0
        if graded_attempts.exists():
            pass_count = graded_attempts.filter(score__gte=examination.total_marks * 0.5).count()
            pass_rate = (pass_count / graded_attempts.count()) * 100

        data = {
            'total_candidates': total_candidates,
            'started_count': started,
            'in_progress_count': in_progress,
            'submitted_count': submitted,
            'graded_count': graded,
            'not_started_count': max(0, not_started),
            'interrupted_count': interrupted,
            'average_score': round(avg_score, 2) if avg_score else None,
            'highest_score': max_score,
            'lowest_score': min_score,
            'pass_rate': round(pass_rate, 2),
        }
        return Response(data)

    @action(detail=True, methods=['get'], url_path='events')
    def events(self, request, pk=None):
        """Get examination audit events."""
        examination = self.get_object()
        events = examination.events.all()

        event_type = request.query_params.get('event_type')
        if event_type:
            events = events.filter(event_type=event_type)

        student_id = request.query_params.get('student')
        if student_id:
            events = events.filter(student_id=student_id)

        page = self.paginate_queryset(events)
        if page is not None:
            serializer = ExaminationEventSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ExaminationEventSerializer(events, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='candidates/bulk')
    def bulk_candidates(self, request, pk=None):
        """Grant or revoke access for multiple candidates."""
        examination = self.get_object()
        serializer = BulkCandidateActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        student_ids = serializer.validated_data['student_ids']
        action = serializer.validated_data['action']

        students = Student.objects.filter(
            id__in=student_ids,
            lecturer=examination.lecturer,
            is_active=True
        )

        with transaction.atomic():
            if action == 'grant':
                for student in students:
                    CandidateAccess.objects.update_or_create(
                        examination=examination,
                        student=student,
                        defaults={'is_eligible': True, 'revoked_at': None}
                    )
            else:  # revoke
                CandidateAccess.objects.filter(
                    examination=examination,
                    student__in=students
                ).update(is_eligible=False, revoked_at=timezone.now())

        log_event(
            examination, 'admin_action',
            description=f'Bulk {action} access for {students.count()} candidates',
            metadata={'action': action, 'count': students.count()},
            request=request
        )

        return Response({'detail': f'Access {action}ed for {students.count()} students.'})

    @action(detail=True, methods=['get'], url_path='candidates')
    def candidates(self, request, pk=None):
        """List eligible candidates for examination."""
        examination = self.get_object()
        accesses = examination.candidate_accesses.select_related('student').all()

        is_eligible = request.query_params.get('is_eligible')
        if is_eligible is not None:
            accesses = accesses.filter(is_eligible=is_eligible.lower() == 'true')

        serializer = CandidateAccessSerializer(accesses, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'], url_path='candidates/(?P<student_id>[^/.]+)')
    def update_candidate(self, request, pk=None, student_id=None):
        """Update individual candidate access."""
        examination = self.get_object()
        try:
            access = examination.candidate_accesses.get(student_id=student_id)
        except CandidateAccess.DoesNotExist:
            return Response({'detail': 'Candidate access not found.'}, status=status.HTTP_404_NOT_FOUND)

        is_eligible = request.data.get('is_eligible')
        if is_eligible is not None:
            access.is_eligible = is_eligible
            if not is_eligible:
                access.revoked_at = timezone.now()
            else:
                access.revoked_at = None
            access.save(update_fields=['is_eligible', 'revoked_at'])

        log_event(
            examination, 'admin_action',
            student=access.student,
            description=f'Candidate access {"granted" if is_eligible else "revoked"}',
            request=request
        )

        return Response(CandidateAccessSerializer(access).data)


class ExaminationQuestionViewSet(viewsets.ModelViewSet):
    """Manage questions within an examination."""
    serializer_class = ExaminationQuestionSerializer
    permission_classes = [CanManageExamination]

    def get_queryset(self):
        exam_id = self.kwargs.get('examination_pk')
        return ExaminationQuestion.objects.filter(examination_id=exam_id).select_related('question')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ExaminationQuestionCreateSerializer
        return ExaminationQuestionSerializer

    def perform_create(self, serializer):
        exam_id = self.kwargs.get('examination_pk')
        examination = Examination.objects.get(id=exam_id)
        self.check_object_permissions(self.request, examination)

        if examination.status != 'draft':
            raise ValidationError('Cannot add questions to non-draft examination.')

        question_id = serializer.validated_data['question_id']
        question = Question.objects.get(id=question_id)

        # Check if question already in exam
        if examination.examination_questions.filter(question=question).exists():
            raise ValidationError('Question already added to this examination.')

        # Get next order
        last_order = examination.examination_questions.aggregate(max_order=Max('order'))['max_order'] or 0

        eq = serializer.save(examination=examination, order=last_order + 1)

        # Update examination totals
        examination.total_marks = examination.examination_questions.aggregate(
            total=Sum('marks')
        )['total'] or 0
        examination.number_of_questions = examination.examination_questions.count()
        examination.save(update_fields=['total_marks', 'number_of_questions'])

    def perform_update(self, serializer):
        examination = self.get_object().examination
        if examination.status != 'draft':
            raise ValidationError('Cannot modify questions in non-draft examination.')
        serializer.save()

    def perform_destroy(self, instance):
        examination = instance.examination
        if examination.status != 'draft':
            raise ValidationError('Cannot remove questions from non-draft examination.')

        instance.delete()
        examination.total_marks = examination.examination_questions.aggregate(
            total=Sum('marks')
        )['total'] or 0
        examination.number_of_questions = examination.examination_questions.count()
        examination.save(update_fields=['total_marks', 'number_of_questions'])


class StudentExaminationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Student-facing examination views.
    Students can view eligible examinations and their own attempts.
    """
    serializer_class = ExaminationDetailSerializer
    permission_classes = [CanAccessExamination]

    def get_queryset(self):
        user = self.request.user
        # Get examinations where student has access
        if hasattr(user, 'student_profile'):
            student = user.student_profile
            exam_ids = CandidateAccess.objects.filter(
                student=student,
                is_eligible=True
            ).values_list('examination_id', flat=True)
            return Examination.objects.filter(
                id__in=exam_ids,
                status='active'
            ).select_related('subject', 'lecturer')
        return Examination.objects.none()

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        now = timezone.now()

        # Filter by accessibility
        filter_type = request.query_params.get('filter', 'all')
        if filter_type == 'upcoming':
            queryset = queryset.filter(exam_date__gte=now.date())
        elif filter_type == 'current':
            queryset = queryset.filter(
                exam_date=now.date(),
                start_time__lte=now.time(),
                end_time__gte=now.time()
            )
        elif filter_type == 'past':
            queryset = queryset.filter(exam_date__lt=now.date())

        serializer = ExaminationListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='attempt')
    def get_attempt(self, request, pk=None):
        """Get or create student's attempt for this examination."""
        examination = self.get_object()
        user = request.user

        if not hasattr(user, 'student_profile'):
            return Response({'detail': 'Student profile required.'}, status=status.HTTP_403_FORBIDDEN)

        student = user.student_profile

        # Check eligibility
        try:
            access = examination.candidate_accesses.get(student=student, is_eligible=True)
        except CandidateAccess.DoesNotExist:
            return Response({'detail': 'Not eligible for this examination.'}, status=status.HTTP_403_FORBIDDEN)

        # Check if exam is accessible
        if not examination.is_accessible:
            if examination.is_upcoming:
                return Response({'detail': 'Examination has not started yet.'}, status=status.HTTP_403_FORBIDDEN)
            else:
                return Response({'detail': 'Examination has ended.'}, status=status.HTTP_403_FORBIDDEN)

        # Check attempt limit
        attempts = examination.attempts.filter(student=student).order_by('-attempt_number')
        if attempts.exists():
            latest = attempts.first()
            if latest.status == 'in_progress':
                # Resume existing attempt
                return Response(ExaminationAttemptSerializer(latest, context={'request': request}).data)
            if latest.attempt_number >= examination.max_attempts:
                return Response({'detail': 'Maximum attempts reached.'}, status=status.HTTP_403_FORBIDDEN)
            attempt_number = latest.attempt_number + 1
        else:
            attempt_number = 1

        # Create new attempt
        with transaction.atomic():
            attempt = ExaminationAttempt.objects.create(
                examination=examination,
                student=student,
                attempt_number=attempt_number,
                allocated_duration_seconds=examination.duration_minutes * 60,
                accumulated_active_seconds=0,
                last_heartbeat_at=timezone.now(),
                status='in_progress',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )

            # Create answer records for all questions
            exam_questions = examination.examination_questions.select_related('question').all()
            answers = []
            for eq in exam_questions:
                answers.append(Answer(
                    attempt=attempt,
                    question=eq.question,
                    examination_question=eq,
                    selected_answers=[],
                    is_flagged=False
                ))
            Answer.objects.bulk_create(answers)

            # Update access attempts_used
            access.attempts_used = attempt_number
            access.save(update_fields=['attempts_used'])

            log_event(
                examination, 'exam_start',
                student=student, attempt=attempt,
                description=f'Started attempt {attempt_number}',
                request=request
            )

        return Response(ExaminationAttemptSerializer(attempt, context={'request': request}).data)


class ExaminationAttemptViewSet(viewsets.ModelViewSet):
    """
    Manage examination attempts (student actions: save answers, submit, heartbeat).
    """
    serializer_class = ExaminationAttemptSerializer
    permission_classes = [IsStudentCandidate]

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'student_profile'):
            return ExaminationAttempt.objects.filter(
                student=user.student_profile
            ).select_related('examination', 'student')
        return ExaminationAttempt.objects.none()

    def retrieve(self, request, *args, **kwargs):
        attempt = self.get_object()
        # Update heartbeat
        attempt.last_heartbeat_at = timezone.now()
        attempt.save(update_fields=['last_heartbeat_at'])
        serializer = self.get_serializer(attempt)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='heartbeat')
    def heartbeat(self, request, pk=None):
        """Heartbeat to keep examination session alive."""
        attempt = self.get_object()

        if attempt.status != 'in_progress':
            return Response({'detail': 'Attempt not in progress.'}, status=status.HTTP_400_BAD_REQUEST)

        # Check timeout
        if attempt.is_timed_out:
            attempt.status = 'expired'
            attempt.save(update_fields=['status'])
            return Response({'detail': 'Examination time expired.'}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        if attempt.last_heartbeat_at:
            delta = (now - attempt.last_heartbeat_at).total_seconds()
            attempt.accumulated_active_seconds += int(delta)

        attempt.last_heartbeat_at = now
        attempt.save(update_fields=['accumulated_active_seconds', 'last_heartbeat_at'])

        return Response({
            'remaining_seconds': attempt.remaining_seconds,
            'accumulated_seconds': attempt.accumulated_active_seconds,
        })

    @action(detail=True, methods=['post'], url_path='pause')
    def pause(self, request, pk=None):
        """Pause examination (student logout or manual pause)."""
        attempt = self.get_object()

        if attempt.status != 'in_progress':
            return Response({'detail': 'Cannot pause non-active attempt.'}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        if attempt.last_heartbeat_at:
            delta = (now - attempt.last_heartbeat_at).total_seconds()
            attempt.accumulated_active_seconds += int(delta)

        attempt.paused_at = now
        attempt.status = 'interrupted'
        attempt.interruption_count += 1
        attempt.save(update_fields=['accumulated_active_seconds', 'paused_at', 'status', 'interruption_count'])

        log_event(
            attempt.examination, 'pause',
            student=attempt.student, attempt=attempt,
            description='Examination paused by student',
            request=request
        )

        return Response({'detail': 'Examination paused.', 'remaining_seconds': attempt.remaining_seconds})

    @action(detail=True, methods=['post'], url_path='resume')
    def resume(self, request, pk=None):
        """Resume paused examination."""
        attempt = self.get_object()

        if attempt.status != 'interrupted':
            return Response({'detail': 'Can only resume interrupted examination.'}, status=status.HTTP_400_BAD_REQUEST)

        # Check if exam is still accessible
        if not attempt.examination.is_accessible:
            return Response({'detail': 'Examination is no longer accessible.'}, status=status.HTTP_403_FORBIDDEN)

        attempt.resumed_at = timezone.now()
        attempt.last_heartbeat_at = timezone.now()
        attempt.status = 'in_progress'
        attempt.save(update_fields=['resumed_at', 'last_heartbeat_at', 'status'])

        log_event(
            attempt.examination, 'resume',
            student=attempt.student, attempt=attempt,
            description='Examination resumed by student',
            request=request
        )

        return Response({'detail': 'Examination resumed.', 'remaining_seconds': attempt.remaining_seconds})

    @action(detail=True, methods=['post'], url_path='answers')
    def save_answers(self, request, pk=None):
        """Save student answers."""
        attempt = self.get_object()

        if attempt.status != 'in_progress':
            return Response({'detail': 'Cannot save answers for non-active attempt.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = AnswerSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        answers_data = serializer.validated_data['answers']
        updated = 0

        with transaction.atomic():
            for ans_data in answers_data:
                question_id = ans_data.get('question_id')
                selected = ans_data.get('selected_answers', [])
                is_flagged = ans_data.get('is_flagged', False)

                try:
                    answer = attempt.answers.get(question_id=question_id)
                    answer.selected_answers = selected
                    answer.is_flagged = is_flagged
                    answer.save(update_fields=['selected_answers', 'is_flagged', 'updated_at'])
                    updated += 1
                except Answer.DoesNotExist:
                    continue

            # Update heartbeat
            now = timezone.now()
            if attempt.last_heartbeat_at:
                delta = (now - attempt.last_heartbeat_at).total_seconds()
                attempt.accumulated_active_seconds += int(delta)
            attempt.last_heartbeat_at = now
            attempt.save(update_fields=['accumulated_active_seconds', 'last_heartbeat_at'])

        log_event(
            attempt.examination, 'answer_save',
            student=attempt.student, attempt=attempt,
            description=f'Saved {updated} answers',
            metadata={'updated_count': updated},
            request=request
        )

        return Response({'detail': f'Saved {updated} answers.', 'remaining_seconds': attempt.remaining_seconds})

    @action(detail=True, methods=['get'], url_path='answers')
    def get_answers(self, request, pk=None):
        """Get all answers for review."""
        attempt = self.get_object()
        answers = attempt.answers.select_related('question', 'examination_question').all()
        serializer = AnswerSerializer(answers, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='submit')
    def submit(self, request, pk=None):
        """Submit examination for grading."""
        attempt = self.get_object()

        if attempt.status != 'in_progress':
            return Response({'detail': 'Cannot submit non-active attempt.'}, status=status.HTTP_400_BAD_REQUEST)

        # Final heartbeat
        now = timezone.now()
        if attempt.last_heartbeat_at:
            delta = (now - attempt.last_heartbeat_at).total_seconds()
            attempt.accumulated_active_seconds += int(delta)

        attempt.submitted_at = now
        attempt.status = 'submitted'
        attempt.save(update_fields=['accumulated_active_seconds', 'submitted_at', 'status'])

        log_event(
            attempt.examination, 'submission',
            student=attempt.student, attempt=attempt,
            description='Examination submitted',
            request=request
        )

        # Trigger grading (async in production)
        self._grade_attempt(attempt)

        return Response({
            'detail': 'Examination submitted successfully.',
            'attempt': ExaminationAttemptSerializer(attempt, context={'request': request}).data
        })

    def _grade_attempt(self, attempt):
        """Auto-grade objective questions."""
        from questions.models import Question

        total_score = 0
        total_marks = 0

        for answer in attempt.answers.select_related('question', 'examination_question'):
            question = answer.question
            eq = answer.examination_question
            total_marks += eq.marks

            if answer.selected_answers:
                is_correct = False
                if question.question_type == 'MCQ':
                    is_correct = (len(answer.selected_answers) == 1 and
                                 answer.selected_answers[0] in question.correct_answers)
                elif question.question_type == 'TRUE_FALSE':
                    is_correct = (len(answer.selected_answers) == 1 and
                                 answer.selected_answers[0] == question.correct_answers[0])
                elif question.question_type == 'MULTIPLE_SELECT':
                    # All selected must be correct, and all correct must be selected
                    selected_set = set(answer.selected_answers)
                    correct_set = set(question.correct_answers)
                    is_correct = selected_set == correct_set

                answer.is_correct = is_correct
                if is_correct:
                    answer.marks_awarded = eq.marks
                    total_score += eq.marks
                else:
                    answer.marks_awarded = 0
                answer.save(update_fields=['is_correct', 'marks_awarded'])

        attempt.score = total_score
        attempt.total_marks = total_marks
        attempt.is_graded = True
        attempt.graded_at = timezone.now()
        attempt.status = 'graded'
        attempt.save(update_fields=['score', 'total_marks', 'is_graded', 'graded_at', 'status'])

        log_event(
            attempt.examination, 'grading',
            student=attempt.student, attempt=attempt,
            description=f'Auto-graded: {total_score}/{total_marks}',
            metadata={'score': str(total_score), 'total_marks': str(total_marks)},
            request=None
        )


class InstructorExaminationMonitorViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Lecturer/Admin monitoring views for active examinations.
    """
    serializer_class = ExaminationAttemptSerializer
    permission_classes = [CanManageExamination]

    def get_queryset(self):
        exam_id = self.kwargs.get('examination_pk')
        return ExaminationAttempt.objects.filter(
            examination_id=exam_id
        ).select_related('student', 'examination').order_by('-started_at')

    @action(detail=False, methods=['get'], url_path='live')
    def live_monitor(self, request, examination_pk=None):
        """Get live monitoring data for active examination."""
        examination = Examination.objects.get(id=examination_pk)
        self.check_object_permissions(request, examination)

        attempts = self.get_queryset()
        in_progress = attempts.filter(status='in_progress')
        interrupted = attempts.filter(status='interrupted')

        data = {
            'examination': ExaminationListSerializer(examination, context={'request': request}).data,
            'total_registered': examination.candidate_accesses.filter(is_eligible=True).count(),
            'started': attempts.exclude(status='in_progress').count() + in_progress.count(),
            'in_progress': in_progress.count(),
            'submitted': attempts.filter(status__in=['submitted', 'graded']).count(),
            'interrupted': interrupted.count(),
            'not_started': examination.candidate_accesses.filter(is_eligible=True).count() - attempts.count(),
            'active_attempts': ExaminationAttemptSerializer(in_progress, many=True, context={'request': request}).data,
            'interrupted_attempts': ExaminationAttemptSerializer(interrupted, many=True, context={'request': request}).data,
        }
        return Response(data)