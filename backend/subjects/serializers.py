from rest_framework import serializers
from subjects.models import Subject


class SubjectSerializer(serializers.ModelSerializer):
    lecturer_name = serializers.CharField(source='lecturer.get_full_name', read_only=True)
    institution_name = serializers.CharField(source='institution.name', read_only=True)

    class Meta:
        model = Subject
        fields = [
            'id', 'title', 'code', 'faculty', 'department', 'level',
            'academic_session', 'semester', 'description', 'is_active',
            'created_at', 'updated_at', 'lecturer_name', 'institution_name'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'lecturer_name', 'institution_name']


class SubjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            'title', 'code', 'faculty', 'department', 'level',
            'academic_session', 'semester', 'description', 'is_active'
        ]

    def validate_title(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Course title is required.")
        return value.strip()

    def validate_code(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Course code is required.")
        return value.strip().upper()

    def validate_faculty(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Faculty is required.")
        return value.strip()

    def validate_department(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Department is required.")
        return value.strip()

    def validate_level(self, value):
        valid_levels = [100, 200, 300, 400, 500]
        if value not in valid_levels:
            raise serializers.ValidationError(f"Invalid level. Must be one of: {valid_levels}")
        return value

    def validate_semester(self, value):
        valid_semesters = ['first', 'second']
        if value not in valid_semesters:
            raise serializers.ValidationError(f"Invalid semester. Must be one of: {valid_semesters}")
        return value

    def validate_academic_session(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Academic session is required.")
        return value.strip()

    def validate(self, attrs):
        # Check for duplicate code within same institution and academic session
        # This will be validated against the request user's institution
        request = self.context.get('request')
        if request and hasattr(request.user, 'profile'):
            institution = request.user.profile.institution
            academic_session = attrs.get('academic_session')
            code = attrs.get('code', '').strip().upper()
            
            if Subject.objects.filter(
                institution=institution,
                code__iexact=code,
                academic_session=academic_session
            ).exists():
                raise serializers.ValidationError({
                    'code': 'A subject with this course code already exists for this institution and academic session.'
                })
        return attrs


class SubjectUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            'title', 'code', 'faculty', 'department', 'level',
            'academic_session', 'semester', 'description', 'is_active'
        ]

    def validate_title(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Course title is required.")
        return value.strip()

    def validate_code(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Course code is required.")
        return value.strip().upper()

    def validate_faculty(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Faculty is required.")
        return value.strip()

    def validate_department(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Department is required.")
        return value.strip()

    def validate_level(self, value):
        valid_levels = [100, 200, 300, 400, 500]
        if value not in valid_levels:
            raise serializers.ValidationError(f"Invalid level. Must be one of: {valid_levels}")
        return value

    def validate_semester(self, value):
        valid_semesters = ['first', 'second']
        if value not in valid_semesters:
            raise serializers.ValidationError(f"Invalid semester. Must be one of: {valid_semesters}")
        return value

    def validate_academic_session(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Academic session is required.")
        return value.strip()