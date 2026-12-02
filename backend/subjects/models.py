from django.db import models
from django.conf import settings


class Subject(models.Model):
    LEVEL_CHOICES = [
        (100, '100 Level'),
        (200, '200 Level'),
        (300, '300 Level'),
        (400, '400 Level'),
        (500, '500 Level'),
    ]

    SEMESTER_CHOICES = [
        ('first', 'First Semester'),
        ('second', 'Second Semester'),
    ]

    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.CASCADE,
        related_name='subjects'
    )
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subjects'
    )
    title = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    faculty = models.CharField(max_length=255)
    department = models.CharField(max_length=255)
    level = models.IntegerField(choices=LEVEL_CHOICES)
    academic_session = models.CharField(max_length=50)
    semester = models.CharField(max_length=20, choices=SEMESTER_CHOICES)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'subjects_subject'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['institution', 'code', 'academic_session'],
                name='unique_subject_code_per_institution_session'
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.title}"

    def clean(self):
        from django.core.exceptions import ValidationError
        # Normalize code for validation
        if self.code:
            self.code = self.code.strip().upper()
        if self.title:
            self.title = self.title.strip()
        if self.faculty:
            self.faculty = self.faculty.strip()
        if self.department:
            self.department = self.department.strip()
        if self.academic_session:
            self.academic_session = self.academic_session.strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)