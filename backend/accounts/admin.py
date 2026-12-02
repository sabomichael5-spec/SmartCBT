from django.contrib import admin
from .models import Institution, UserProfile


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ['name', 'institution_type', 'registration_number', 'email', 'phone', 'is_active', 'created_at']
    list_filter = ['institution_type', 'is_active', 'created_at']
    search_fields = ['name', 'registration_number', 'email']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'institution_type', 'registration_number', 'logo')
        }),
        ('Contact Details', {
            'fields': ('address', 'email', 'phone')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'institution', 'role', 'created_at']
    list_filter = ['role', 'institution', 'created_at']
    search_fields = ['user__username', 'user__email', 'institution__name']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['user', 'institution']