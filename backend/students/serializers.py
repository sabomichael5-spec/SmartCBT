from rest_framework import serializers
from students.models import Student


class StudentSerializer(serializers.ModelSerializer):
    lecturer_name = serializers.CharField(source='lecturer.get_full_name', read_only=True)
    institution_name = serializers.CharField(source='institution.name', read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'full_name', 'matric_number', 'department', 'level',
            'programme', 'academic_session', 'campus', 'is_active',
            'created_at', 'updated_at', 'lecturer_name', 'institution_name'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'lecturer_name', 'institution_name']


class StudentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'full_name', 'matric_number', 'department', 'level',
            'programme', 'academic_session', 'campus', 'is_active'
        ]

    def validate_full_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Full name is required.")
        return value.strip()

    def validate_matric_number(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Matriculation number is required.")
        return value.strip().upper()

    def validate_department(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Department is required.")
        return value.strip()

    def validate_level(self, value):
        valid_levels = [100, 200, 300, 400, 500]
        if value not in valid_levels:
            raise serializers.ValidationError(f"Invalid level. Must be one of: {valid_levels}")
        return value

    def validate_academic_session(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Academic session is required.")
        return value.strip()

    def validate(self, attrs):
        # Check for duplicate matric number within same lecturer's records
        request = self.context.get('request')
        if request and hasattr(request.user, 'profile'):
            lecturer = request.user
            matric_number = attrs.get('matric_number', '').strip().upper()
            
            if Student.objects.filter(
                lecturer=lecturer,
                matric_number__iexact=matric_number
            ).exists():
                raise serializers.ValidationError({
                    'matric_number': 'A student with this matriculation number already exists in your records.'
                })
        return attrs


class StudentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'full_name', 'matric_number', 'department', 'level',
            'programme', 'academic_session', 'campus', 'is_active'
        ]

    def validate_full_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Full name is required.")
        return value.strip()

    def validate_matric_number(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Matriculation number is required.")
        return value.strip().upper()

    def validate_department(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Department is required.")
        return value.strip()

    def validate_level(self, value):
        valid_levels = [100, 200, 300, 400, 500]
        if value not in valid_levels:
            raise serializers.ValidationError(f"Invalid level. Must be one of: {valid_levels}")
        return value

    def validate_academic_session(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Academic session is required.")
        return value.strip()

    def validate(self, attrs):
        # Check for duplicate matric number within same lecturer's records (excluding current instance)
        request = self.context.get('request')
        if request and hasattr(request.user, 'profile'):
            lecturer = request.user
            matric_number = attrs.get('matric_number', '').strip().upper()
            
            queryset = Student.objects.filter(
                lecturer=lecturer,
                matric_number__iexact=matric_number
            )
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)
            
            if queryset.exists():
                raise serializers.ValidationError({
                    'matric_number': 'A student with this matriculation number already exists in your records.'
                })
        return attrs