from rest_framework import serializers
from django.db import transaction
from django.utils import timezone

from .models import (
    Examination,
    ExaminationQuestion,
    CandidateAccess,
    ExaminationAttempt,
    Answer,
    ExaminationEvent,
)
from subjects.models import Subject
from questions.models import Question
from students.models import Student


class ExaminationQuestionSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(source='question.question_text', read_only=True)
    question_type = serializers.CharField(source='question.question_type', read_only=True)
    options = serializers.JSONField(source='question.options', read_only=True)
    topic = serializers.CharField(source='question.topic', read_only=True)
    difficulty = serializers.CharField(source='question.difficulty', read_only=True)

    class Meta:
        model = ExaminationQuestion
        fields = [
            'id', 'question', 'question_text', 'question_type',
            'options', 'topic', 'difficulty', 'order', 'marks'
        ]
        read_only_fields = ['id', 'question_text', 'question_type', 'options', 'topic', 'difficulty']


class ExaminationQuestionCreateSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    order = serializers.IntegerField(required=False, default=0)
    marks = serializers.DecimalField(max_digits=6, decimal_places=2)

    def validate_question_id(self, value):
        try:
            question = Question.objects.get(id=value, is_active=True)
        except Question.DoesNotExist:
            raise serializers.ValidationError('Question not found or inactive.')
        return value


class CandidateAccessSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_matric = serializers.CharField(source='student.matric_number', read_only=True)

    class Meta:
        model = CandidateAccess
        fields = [
            'id', 'student', 'student_name', 'student_matric',
            'is_eligible', 'attempts_used', 'granted_at', 'revoked_at'
        ]
        read_only_fields = ['id', 'attempts_used', 'granted_at', 'revoked_at']


class ExaminationListSerializer(serializers.ModelSerializer):
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    subject_title = serializers.CharField(source='subject.title', read_only=True)
    lecturer_name = serializers.CharField(source='lecturer.get_full_name', read_only=True)
    candidate_count = serializers.SerializerMethodField()
    attempt_count = serializers.SerializerMethodField()

    class Meta:
        model = Examination
        fields = [
            'id', 'title', 'subject', 'subject_code', 'subject_title',
            'lecturer_name', 'status', 'exam_date', 'start_time', 'end_time',
            'duration_minutes', 'total_marks', 'number_of_questions',
            'shuffle_questions', 'shuffle_options', 'max_attempts',
            'show_score_immediately', 'candidate_count', 'attempt_count',
            'created_at', 'updated_at', 'activated_at', 'completed_at'
        ]

    def get_candidate_count(self, obj):
        return obj.candidate_accesses.filter(is_eligible=True).count()

    def get_attempt_count(self, obj):
        return obj.attempts.count()


class ExaminationDetailSerializer(serializers.ModelSerializer):
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    subject_title = serializers.CharField(source='subject.title', read_only=True)
    lecturer_name = serializers.CharField(source='lecturer.get_full_name', read_only=True)
    institution_name = serializers.CharField(source='institution.name', read_only=True)
    examination_questions = ExaminationQuestionSerializer(many=True, read_only=True)
    candidate_accesses = CandidateAccessSerializer(many=True, read_only=True)
    candidate_count = serializers.SerializerMethodField()
    attempt_count = serializers.SerializerMethodField()
    submitted_count = serializers.SerializerMethodField()
    in_progress_count = serializers.SerializerMethodField()
    is_accessible = serializers.BooleanField(read_only=True)
    is_upcoming = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Examination
        fields = [
            'id', 'title', 'description', 'instructions', 'subject', 'subject_code',
            'subject_title', 'lecturer', 'lecturer_name', 'institution_name',
            'status', 'exam_date', 'start_time', 'end_time', 'duration_minutes',
            'total_marks', 'number_of_questions', 'shuffle_questions',
            'shuffle_options', 'max_attempts', 'show_score_immediately',
            'access_code', 'examination_questions', 'candidate_accesses',
            'candidate_count', 'attempt_count', 'submitted_count',
            'in_progress_count', 'is_accessible', 'is_upcoming', 'is_expired',
            'created_at', 'updated_at', 'activated_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'lecturer', 'institution', 'total_marks', 'number_of_questions',
            'created_at', 'updated_at', 'activated_at', 'completed_at'
        ]

    def get_candidate_count(self, obj):
        return obj.candidate_accesses.filter(is_eligible=True).count()

    def get_attempt_count(self, obj):
        return obj.attempts.count()

    def get_submitted_count(self, obj):
        return obj.attempts.filter(status__in=['submitted', 'graded']).count()

    def get_in_progress_count(self, obj):
        return obj.attempts.filter(status='in_progress').count()


class ExaminationCreateSerializer(serializers.ModelSerializer):
    questions = ExaminationQuestionCreateSerializer(many=True, required=False, write_only=True)
    eligible_student_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True,
        help_text="List of student IDs to grant access"
    )

    class Meta:
        model = Examination
        fields = [
            'title', 'description', 'instructions', 'subject',
            'exam_date', 'start_time', 'end_time', 'duration_minutes',
            'shuffle_questions', 'shuffle_options', 'max_attempts',
            'show_score_immediately', 'access_code',
            'questions', 'eligible_student_ids'
        ]

    def validate_subject(self, value):
        user = self.context['request'].user
        if hasattr(user, 'profile') and user.profile.role != 'ADMIN':
            if value.lecturer != user:
                raise serializers.ValidationError('You can only create examinations for your own subjects.')
        return value

    def validate(self, attrs):
        # Validate time/duration consistency
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')
        duration = attrs.get('duration_minutes')

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})

        if start_time and end_time and duration:
            from datetime import datetime
            start_dt = datetime.combine(datetime.today(), start_time)
            end_dt = datetime.combine(datetime.today(), end_time)
            expected = int((end_dt - start_dt).total_seconds() / 60)
            if expected != duration:
                raise serializers.ValidationError({
                    'duration_minutes': f'Duration ({duration} min) does not match time difference ({expected} min).'
                })

        return attrs

    def create(self, validated_data):
        questions_data = validated_data.pop('questions', [])
        eligible_student_ids = validated_data.pop('eligible_student_ids', [])

        user = self.context['request'].user
        subject = validated_data['subject']

        with transaction.atomic():
            examination = Examination.objects.create(
                institution=subject.institution,
                lecturer=user,
                **validated_data
            )

            # Add questions
            total_marks = 0
            for idx, q_data in enumerate(questions_data):
                question = Question.objects.get(id=q_data['question_id'])
                eq = ExaminationQuestion.objects.create(
                    examination=examination,
                    question=question,
                    order=q_data.get('order', idx),
                    marks=q_data['marks']
                )
                total_marks += eq.marks

            # Update examination totals
            examination.total_marks = total_marks
            examination.number_of_questions = len(questions_data)
            examination.save(update_fields=['total_marks', 'number_of_questions'])

            # Grant access to eligible students
            if eligible_student_ids:
                students = Student.objects.filter(
                    id__in=eligible_student_ids,
                    lecturer=user,
                    is_active=True
                )
                for student in students:
                    CandidateAccess.objects.get_or_create(
                        examination=examination,
                        student=student,
                        defaults={'is_eligible': True}
                    )

        return examination


class ExaminationUpdateSerializer(serializers.ModelSerializer):
    questions = ExaminationQuestionCreateSerializer(many=True, required=False, write_only=True)
    eligible_student_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True,
    )

    class Meta:
        model = Examination
        fields = [
            'title', 'description', 'instructions',
            'exam_date', 'start_time', 'end_time', 'duration_minutes',
            'shuffle_questions', 'shuffle_options', 'max_attempts',
            'show_score_immediately', 'access_code',
            'questions', 'eligible_student_ids'
        ]

    def validate(self, attrs):
        # Prevent modification of active/completed exams
        if self.instance and self.instance.status in ['active', 'completed']:
            raise serializers.ValidationError(
                'Cannot modify an active or completed examination. Disable it first.'
            )
        return super().validate(attrs)

    def update(self, instance, validated_data):
        questions_data = validated_data.pop('questions', None)
        eligible_student_ids = validated_data.pop('eligible_student_ids', None)

        with transaction.atomic():
            # Update basic fields
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

            # Update questions if provided
            if questions_data is not None:
                instance.examination_questions.all().delete()
                total_marks = 0
                for idx, q_data in enumerate(questions_data):
                    question = Question.objects.get(id=q_data['question_id'])
                    eq = ExaminationQuestion.objects.create(
                        examination=instance,
                        question=question,
                        order=q_data.get('order', idx),
                        marks=q_data['marks']
                    )
                    total_marks += eq.marks
                instance.total_marks = total_marks
                instance.number_of_questions = len(questions_data)
                instance.save(update_fields=['total_marks', 'number_of_questions'])

            # Update eligible students if provided
            if eligible_student_ids is not None:
                # Revoke access for students not in list
                instance.candidate_accesses.exclude(
                    student_id__in=eligible_student_ids
                ).update(is_eligible=False, revoked_at=timezone.now())

                # Grant access to new students
                students = Student.objects.filter(
                    id__in=eligible_student_ids,
                    lecturer=instance.lecturer,
                    is_active=True
                )
                for student in students:
                    CandidateAccess.objects.update_or_create(
                        examination=instance,
                        student=student,
                        defaults={'is_eligible': True, 'revoked_at': None}
                    )

        return instance


class ExaminationStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Examination.STATUS_CHOICES)

    def validate_status(self, value):
        instance = self.instance
        if instance:
            current = instance.status
            # Define valid transitions
            valid_transitions = {
                'draft': ['active', 'disabled'],
                'active': ['disabled', 'completed'],
                'disabled': ['active', 'draft'],
                'completed': [],  # No transitions from completed
            }
            if value not in valid_transitions.get(current, []):
                raise serializers.ValidationError(
                    f'Cannot change status from {current} to {value}.'
                )
        return value


class ExaminationAttemptSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_matric = serializers.CharField(source='student.matric_number', read_only=True)
    examination_title = serializers.CharField(source='examination.title', read_only=True)
    remaining_seconds = serializers.IntegerField(read_only=True)
    is_timed_out = serializers.BooleanField(read_only=True)

    class Meta:
        model = ExaminationAttempt
        fields = [
            'id', 'examination', 'examination_title', 'student', 'student_name',
            'student_matric', 'attempt_number', 'status',
            'started_at', 'submitted_at', 'graded_at',
            'allocated_duration_seconds', 'accumulated_active_seconds',
            'last_heartbeat_at', 'paused_at', 'resumed_at',
            'interruption_count', 'remaining_seconds', 'is_timed_out',
            'score', 'total_marks', 'is_graded',
            'ip_address', 'user_agent'
        ]
        read_only_fields = fields


class AnswerSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(source='question.question_text', read_only=True)
    question_type = serializers.CharField(source='question.question_type', read_only=True)
    options = serializers.JSONField(source='question.options', read_only=True)
    correct_answers = serializers.JSONField(source='question.correct_answers', read_only=True)
    question_marks = serializers.DecimalField(source='examination_question.marks', max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = Answer
        fields = [
            'id', 'question', 'question_text', 'question_type',
            'options', 'correct_answers', 'question_marks',
            'selected_answers', 'is_correct', 'marks_awarded',
            'answered_at', 'updated_at', 'is_flagged'
        ]
        read_only_fields = [
            'id', 'question_text', 'question_type', 'options',
            'correct_answers', 'question_marks', 'is_correct',
            'marks_awarded', 'answered_at', 'updated_at'
        ]


class AnswerSubmitSerializer(serializers.Serializer):
    answers = serializers.ListField(
        child=serializers.DictField(child=serializers.JSONField()),
        help_text="List of {question_id, selected_answers, is_flagged}"
    )


class ExaminationEventSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_matric = serializers.CharField(source='student.matric_number', read_only=True)

    class Meta:
        model = ExaminationEvent
        fields = [
            'id', 'examination', 'student', 'student_name', 'student_matric',
            'attempt', 'event_type', 'description', 'metadata',
            'ip_address', 'user_agent', 'created_at'
        ]
        read_only_fields = fields


# Statistics serializers
class ExaminationStatsSerializer(serializers.Serializer):
    total_candidates = serializers.IntegerField()
    started_count = serializers.IntegerField()
    in_progress_count = serializers.IntegerField()
    submitted_count = serializers.IntegerField()
    graded_count = serializers.IntegerField()
    not_started_count = serializers.IntegerField()
    interrupted_count = serializers.IntegerField()
    average_score = serializers.DecimalField(max_digits=6, decimal_places=2, required=False)
    highest_score = serializers.DecimalField(max_digits=6, decimal_places=2, required=False)
    lowest_score = serializers.DecimalField(max_digits=6, decimal_places=2, required=False)
    pass_rate = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)


class BulkCandidateActionSerializer(serializers.Serializer):
    student_ids = serializers.ListField(child=serializers.UUIDField())
    action = serializers.ChoiceField(choices=['grant', 'revoke'])

    def validate_student_ids(self, value):
        if not value:
            raise serializers.ValidationError('At least one student ID is required.')
        return value