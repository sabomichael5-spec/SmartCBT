from django.db import models
from django.conf import settings


class Institution(models.Model):
    INSTITUTION_TYPES = [
        ('university', 'University'),
        ('polytechnic', 'Polytechnic'),
    ]

    name = models.CharField(max_length=255)
    institution_type = models.CharField(max_length=20, choices=INSTITUTION_TYPES)
    registration_number = models.CharField(max_length=100, blank=True, default='')
    logo = models.ImageField(upload_to='institution_logos/', blank=True, null=True)
    address = models.TextField()
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=50, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts_institution'
        ordering = ['name']

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('ADMIN', 'ADMIN'),
        ('LECTURER', 'LECTURER'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    institution = models.ForeignKey(
        Institution,
        on_delete=models.PROTECT,
        related_name='user_profiles'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts_userprofile'
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                name='unique_user_profile'
            ),
        ]

    def __str__(self):
        return f"{self.user.username} ({self.role}) - {self.institution.name}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.role not in dict(self.ROLE_CHOICES):
            raise ValidationError({'role': 'Invalid role. Must be ADMIN or LECTURER.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)