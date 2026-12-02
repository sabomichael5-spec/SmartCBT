import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator


class Examination(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('disabled', 'Disabled'),
        ('completed', 'Completed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.CASCADE,
        related_name='examinations'
    )
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='examinations'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.CASCADE,
        related_name='examinations'
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    instructions = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Scheduling
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(480)],
        help_text="Duration in minutes (max 480 minutes / 8 hours)"
    )
    
    # Configuration
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    number_of_questions = models.PositiveIntegerField(default=0)
    shuffle_questions = models.BooleanField(default=True)
    shuffle_options = models.BooleanField(default=True)
    max_attempts = models.PositiveIntegerField(default=1)
    show_score_immediately = models.BooleanField(default=False)
    
    # Access control
    access_code = models.CharField(max_length=50, blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'examinations_examination'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['institution', 'status']),
            models.Index(fields=['lecturer', 'status']),
            models.Index(fields=['subject', 'status']),
            models.Index(fields=['exam_date', 'status']),
        ]

    def __str__(self):
        return f"{self.title} ({self.subject.code})"

    def clean(self):
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError({'end_time': 'End time must be after start time.'})
        
        if self.duration_minutes and self.duration_minutes > 480:
            raise ValidationError({'duration_minutes': 'Duration cannot exceed 480 minutes (8 hours).'})

        # Validate end_time matches duration
        if self.start_time and self.end_time and self.duration_minutes:
            from datetime import datetime, timedelta
            start_dt = datetime.combine(datetime.today(), self.start_time)
            end_dt = datetime.combine(datetime.today(), self.end_time)
            expected_duration = int((end_dt - start_dt).total_seconds() / 60)
            if expected_duration != self.duration_minutes:
                raise ValidationError({
                    'duration_minutes': f'Duration ({self.duration_minutes} min) does not match time difference ({expected_duration} min).'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_accessible(self):
        """Check if examination is currently accessible to students."""
        from django.utils import timezone
        now = timezone.now()
        exam_start = timezone.make_aware(
            timezone.datetime.combine(self.exam_date, self.start_time)
        )
        exam_end = timezone.make_aware(
            timezone.datetime.combine(self.exam_date, self.end_time)
        )
        return (
            self.status == 'active' and
            now >= exam_start and
            now <= exam_end
        )

    @property
    def is_upcoming(self):
        """Check if examination is upcoming (not yet started)."""
        from django.utils import timezone
        now = timezone.now()
        exam_start = timezone.make_aware(
            timezone.datetime.combine(self.exam_date, self.start_time)
        )
        return self.status == 'active' and now < exam_start

    @property
    def is_expired(self):
        """Check if examination has ended."""
        from django.utils import timezone
        now = timezone.now()
        exam_end = timezone.make_aware(
            timezone.datetime.combine(self.exam_date, self.end_time)
        )
        return now > exam_end


class ExaminationQuestion(models.Model):
    """Links questions to examinations with order and marks."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    examination = models.ForeignKey(
        Examination,
        on_delete=models.CASCADE,
        related_name='examination_questions'
    )
    question = models.ForeignKey(
        'questions.Question',
        on_delete=models.CASCADE,
        related_name='examination_links'
    )
    order = models.PositiveIntegerField(default=0)
    marks = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(0.01)])

    class Meta:
        db_table = 'examinations_examinationquestion'
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['examination', 'question'],
                name='unique_question_per_examination'
            ),
        ]

    def __str__(self):
        return f"{self.examination.title} - Q{self.order}: {self.question.question_text[:50]}"


class CandidateAccess(models.Model):
    """Manages student access to examinations."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    examination = models.ForeignKey(
        Examination,
        on_delete=models.CASCADE,
        related_name='candidate_accesses'
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='examination_accesses'
    )
    is_eligible = models.BooleanField(default=True)
    attempts_used = models.PositiveIntegerField(default=0)
    granted_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'examinations_candidateaccess'
        constraints = [
            models.UniqueConstraint(
                fields=['examination', 'student'],
                name='unique_student_per_examination'
            ),
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.examination.title}"


class ExaminationAttempt(models.Model):
    """Tracks a student's attempt at an examination."""
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('graded', 'Graded'),
        ('interrupted', 'Interrupted'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    examination = models.ForeignKey(
        Examination,
        on_delete=models.CASCADE,
        related_name='attempts'
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='examination_attempts'
    )
    attempt_number = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    
    # Server-controlled timer
    allocated_duration_seconds = models.PositiveIntegerField(default=0)
    accumulated_active_seconds = models.PositiveIntegerField(default=0)
    last_heartbeat_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)
    resumed_at = models.DateTimeField(null=True, blank=True)
    interruption_count = models.PositiveIntegerField(default=0)
    
    # Results
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_graded = models.BooleanField(default=False)
    
    # Metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'examinations_examinationattempt'
        ordering = ['-started_at']
        constraints = [
            models.UniqueConstraint(
                fields=['examination', 'student', 'attempt_number'],
                name='unique_attempt_per_student'
            ),
        ]
        indexes = [
            models.Index(fields=['examination', 'student', 'status']),
            models.Index(fields=['status', 'last_heartbeat_at']),
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.examination.title} (Attempt {self.attempt_number})"

    @property
    def remaining_seconds(self):
        """Calculate remaining time based on server state."""
        if self.status != 'in_progress':
            return 0
        return max(0, self.allocated_duration_seconds - self.accumulated_active_seconds)

    @property
    def is_timed_out(self):
        """Check if the attempt has timed out."""
        return self.remaining_seconds <= 0


class Answer(models.Model):
    """Stores student's answers to examination questions."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(
        ExaminationAttempt,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    question = models.ForeignKey(
        'questions.Question',
        on_delete=models.CASCADE,
        related_name='answers'
    )
    examination_question = models.ForeignKey(
        ExaminationQuestion,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    selected_answers = models.JSONField(default=list, blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    marks_awarded = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    answered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_flagged = models.BooleanField(default=False)

    class Meta:
        db_table = 'examinations_answer'
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='unique_answer_per_attempt'
            ),
        ]

    def __str__(self):
        return f"Answer for {self.question} in {self.attempt}"


class ExaminationEvent(models.Model):
    """Audit log for examination events."""
    EVENT_TYPES = [
        ('login', 'Student Login'),
        ('exam_start', 'Examination Started'),
        ('answer_save', 'Answer Saved'),
        ('pause', 'Examination Paused'),
        ('resume', 'Examination Resumed'),
        ('network_interrupt', 'Network Interruption'),
        ('logout', 'Student Logout'),
        ('submission', 'Examination Submitted'),
        ('grading', 'Auto Grading Completed'),
        ('recovery', 'Examination Recovery'),
        ('admin_action', 'Administrative Action'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    examination = models.ForeignKey(
        Examination,
        on_delete=models.CASCADE,
        related_name='events'
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='examination_events'
    )
    attempt = models.ForeignKey(
        ExaminationAttempt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='events'
    )
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    description = models.TextField(blank=True, default='')
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'examinations_examinationevent'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['examination', 'event_type', 'created_at']),
            models.Index(fields=['attempt', 'created_at']),
        ]

    def __str__(self):
        return f"{self.event_type} - {self.examination.title} - {self.created_at}"