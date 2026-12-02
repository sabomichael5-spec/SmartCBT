from django.db import models
from django.conf import settings


class Student(models.Model):
    LEVEL_CHOICES = [
        (100, '100 Level'),
        (200, '200 Level'),
        (300, '300 Level'),
        (400, '400 Level'),
        (500, '500 Level'),
    ]

    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.CASCADE,
        related_name='students'
    )
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='students'
    )
    full_name = models.CharField(max_length=255)
    matric_number = models.CharField(max_length=50)
    department = models.CharField(max_length=255)
    level = models.IntegerField(choices=LEVEL_CHOICES)
    programme = models.CharField(max_length=255, blank=True, default='')
    academic_session = models.CharField(max_length=50)
    campus = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'students_student'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['lecturer', 'matric_number'],
                name='unique_matric_per_lecturer',
                violation_error_message='A student with this matriculation number already exists for this lecturer.'
            ),
        ]

    def __str__(self):
        return f"{self.matric_number} - {self.full_name}"

    def clean(self):
        from django.core.exceptions import ValidationError
        # Normalize matric number for validation
        if self.matric_number:
            self.matric_number = self.matric_number.strip().upper()
        if self.full_name:
            self.full_name = self.full_name.strip()
        if self.department:
            self.department = self.department.strip()
        if self.programme:
            self.programme = self.programme.strip()
        if self.academic_session:
            self.academic_session = self.academic_session.strip()
        if self.campus:
            self.campus = self.campus.strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)