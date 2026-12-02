from django.contrib import admin
from students.models import Student
from students.import_models import ImportBatch


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['matric_number', 'full_name', 'department', 'level', 'academic_session', 'is_active', 'lecturer', 'institution', 'created_at']
    list_filter = ['is_active', 'level', 'academic_session', 'institution', 'department', 'campus']
    search_fields = ['matric_number', 'full_name', 'department', 'programme', 'lecturer__username', 'lecturer__email']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    list_select_related = ['institution', 'lecturer']


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ['id', 'file_name', 'status', 'total_rows', 'valid_rows', 'invalid_rows', 'lecturer', 'institution', 'created_at']
    list_filter = ['status', 'institution', 'lecturer']
    search_fields = ['file_name', 'lecturer__username', 'lecturer__email']
    readonly_fields = ['id', 'created_at', 'expires_at', 'confirmed_at', 'preview_data']
    ordering = ['-created_at']
    list_select_related = ['institution', 'lecturer']