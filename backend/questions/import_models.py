import uuid
from datetime import timedelta
from django.db import models
from django.conf import settings
from django.utils import timezone


class ImportBatch(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_import_batches'
    )
    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.CASCADE,
        related_name='question_import_batches'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.CASCADE,
        related_name='question_import_batches'
    )
    file_name = models.CharField(max_length=255, blank=True, default='')
    source_type = models.CharField(
        max_length=20,
        choices=[('file', 'File'), ('text', 'Pasted Text')],
        default='file'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_questions = models.IntegerField(default=0)
    valid_questions = models.IntegerField(default=0)
    invalid_questions = models.IntegerField(default=0)
    duplicate_questions = models.IntegerField(default=0)
    preview_data = models.JSONField(default=dict)  # Store preview data for confirmation
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'questions_importbatch'
        ordering = ['-created_at']

    def __str__(self):
        return f"ImportBatch {self.id} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def can_confirm(self):
        return self.status == 'pending' and not self.is_expired