from django.contrib import admin
from subjects.models import Subject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'title', 'faculty', 'department', 'level', 'academic_session', 'semester', 'is_active', 'lecturer', 'created_at']
    list_filter = ['is_active', 'level', 'semester', 'academic_session', 'institution', 'faculty', 'department']
    search_fields = ['code', 'title', 'faculty', 'department', 'lecturer__username', 'lecturer__email']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    list_select_related = ['institution', 'lecturer']