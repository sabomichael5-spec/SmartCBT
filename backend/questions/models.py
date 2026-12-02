import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator


class Question(models.Model):
    QUESTION_TYPE_CHOICES = [
        ('MCQ', 'Multiple Choice Question'),
        ('TRUE_FALSE', 'True/False'),
        ('MULTIPLE_SELECT', 'Multiple Select'),
    ]

    DIFFICULTY_CHOICES = [
        ('EASY', 'Easy'),
        ('MEDIUM', 'Medium'),
        ('HARD', 'Hard'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.CASCADE,
        related_name='questions'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.CASCADE,
        related_name='questions'
    )
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES)
    options = models.JSONField(default=dict, blank=True)
    correct_answers = models.JSONField(default=list, blank=True)
    marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    topic = models.CharField(max_length=255, blank=True, default='')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, blank=True, default='')
    image = models.ImageField(upload_to='questions/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'questions_question'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['institution', 'subject']),
            models.Index(fields=['lecturer', 'is_active']),
            models.Index(fields=['question_type']),
            models.Index(fields=['topic']),
            models.Index(fields=['difficulty']),
        ]

    def __str__(self):
        return f"{self.question_type} - {self.question_text[:50]}..."

    def clean(self):
        # Normalize text fields
        if self.question_text:
            self.question_text = self.question_text.strip()
        if self.topic:
            self.topic = self.topic.strip()

        # Validate question text
        if not self.question_text:
            raise ValidationError({'question_text': 'Question text is required.'})

        # Validate marks
        if self.marks is not None and self.marks <= 0:
            raise ValidationError({'marks': 'Marks must be greater than zero.'})

        # Validate question type specific rules
        self._validate_question_type()

    def _validate_question_type(self):
        question_type = self.question_type
        options = self.options or {}
        correct_answers = self.correct_answers or []

        if question_type == 'MCQ':
            self._validate_mcq(options, correct_answers)
        elif question_type == 'TRUE_FALSE':
            self._validate_true_false(options, correct_answers)
        elif question_type == 'MULTIPLE_SELECT':
            self._validate_multiple_select(options, correct_answers)

    def _validate_mcq(self, options, correct_answers):
        # Must have at least two options
        if len(options) < 2:
            raise ValidationError({'options': 'MCQ must have at least two options.'})

        # Each option must have a unique identifier
        option_keys = set(options.keys())
        if len(option_keys) != len(options):
            raise ValidationError({'options': 'Option identifiers must be unique.'})

        # Exactly one correct answer
        if len(correct_answers) != 1:
            raise ValidationError({'correct_answers': 'MCQ must have exactly one correct answer.'})

        # Correct answer must exist in options
        correct = correct_answers[0] if correct_answers else None
        if correct not in option_keys:
            raise ValidationError({'correct_answers': f'Correct answer "{correct}" not found in options.'})

    def _validate_true_false(self, options, correct_answers):
        # For True/False, we don't require options to be provided
        # The answer should be either TRUE or FALSE
        if len(correct_answers) != 1:
            raise ValidationError({'correct_answers': 'True/False must have exactly one correct answer.'})

        correct = correct_answers[0] if correct_answers else None
        if correct not in ['TRUE', 'FALSE']:
            raise ValidationError({'correct_answers': 'True/False answer must be either TRUE or FALSE.'})

    def _validate_multiple_select(self, options, correct_answers):
        # Must have at least two options
        if len(options) < 2:
            raise ValidationError({'options': 'Multiple Select must have at least two options.'})

        # Each option must have a unique identifier
        option_keys = set(options.keys())
        if len(option_keys) != len(options):
            raise ValidationError({'options': 'Option identifiers must be unique.'})

        # Must have at least one correct answer
        if len(correct_answers) < 1:
            raise ValidationError({'correct_answers': 'Multiple Select must have at least one correct answer.'})

        # Every correct answer must correspond to an existing option
        for correct in correct_answers:
            if correct not in option_keys:
                raise ValidationError({'correct_answers': f'Correct answer "{correct}" not found in options.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def option_list(self):
        """Return options as a sorted list of (key, value) tuples"""
        if isinstance(self.options, dict):
            return sorted(self.options.items())
        return []

    @property
    def correct_answer_display(self):
        """Return correct answers as comma-separated string"""
        if isinstance(self.correct_answers, list):
            return ', '.join(self.correct_answers)
        return str(self.correct_answers)