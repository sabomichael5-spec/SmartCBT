from rest_framework import serializers
from .models import Question
from .import_models import ImportBatch
from .parser import QuestionParser


class QuestionSerializer(serializers.ModelSerializer):
    option_list = serializers.SerializerMethodField()
    correct_answer_display = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = [
            'id', 'institution', 'subject', 'lecturer',
            'question_text', 'question_type', 'options', 'correct_answers',
            'marks', 'topic', 'difficulty', 'image',
            'is_active', 'created_at', 'updated_at',
            'option_list', 'correct_answer_display'
        ]
        read_only_fields = ['id', 'institution', 'lecturer', 'created_at', 'updated_at', 'option_list', 'correct_answer_display']

    def get_option_list(self, obj):
        return obj.option_list

    def get_correct_answer_display(self, obj):
        return obj.correct_answer_display

    def validate(self, attrs):
        # Ensure subject belongs to the same institution
        subject = attrs.get('subject')
        if subject:
            request = self.context.get('request')
            if request and hasattr(request.user, 'profile'):
                if subject.institution != request.user.profile.institution:
                    raise serializers.ValidationError({'subject': 'Subject must belong to your institution.'})
        return attrs


class QuestionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""
    option_count = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = [
            'id', 'question_text', 'question_type', 'marks',
            'topic', 'difficulty', 'is_active', 'created_at', 'option_count'
        ]

    def get_option_count(self, obj):
        return len(obj.options) if isinstance(obj.options, dict) else 0


class QuestionImportPreviewSerializer(serializers.Serializer):
    file = serializers.FileField(required=False, allow_null=True)
    text_content = serializers.CharField(required=False, allow_blank=True)
    source_type = serializers.ChoiceField(choices=[('file', 'File'), ('text', 'Pasted Text')], default='file')

    def validate(self, attrs):
        file = attrs.get('file')
        text_content = attrs.get('text_content')
        source_type = attrs.get('source_type')

        if source_type == 'file' and not file:
            raise serializers.ValidationError({'file': 'File is required when source_type is file.'})
        if source_type == 'text' and not text_content:
            raise serializers.ValidationError({'text_content': 'Text content is required when source_type is text.'})
        if source_type == 'file' and file:
            # Validate file type
            if not file.name.endswith('.txt'):
                raise serializers.ValidationError({'file': 'Only .txt files are allowed.'})
            # Validate file size (max 5MB)
            if file.size > 5 * 1024 * 1024:
                raise serializers.ValidationError({'file': 'File size must not exceed 5MB.'})
        return attrs


class QuestionImportPreviewUpdateSerializer(serializers.Serializer):
    """Serializer for updating a pending import batch's preview data"""
    questions = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        max_length=200
    )

    def validate_questions(self, value):
        """Validate each question in the list has required fields"""
        for idx, q in enumerate(value):
            if not isinstance(q, dict):
                raise serializers.ValidationError({str(idx): 'Each question must be an object.'})
            # Required fields
            required = ['question_text', 'question_type', 'options', 'correct_answers', 'marks']
            for field in required:
                if field not in q:
                    raise serializers.ValidationError({str(idx): f'Missing required field: {field}'})
            # Validate question_type
            if q['question_type'] not in ['MCQ', 'TRUE_FALSE', 'MULTIPLE_SELECT']:
                raise serializers.ValidationError({str(idx): f'Invalid question_type: {q["question_type"]}'})
            # Validate options is a dict
            if not isinstance(q['options'], dict):
                raise serializers.ValidationError({str(idx): 'options must be an object'})
            # Validate correct_answers is a list
            if not isinstance(q['correct_answers'], list):
                raise serializers.ValidationError({str(idx): 'correct_answers must be a list'})
        return value


class ParsedQuestionSerializer(serializers.Serializer):
    block_number = serializers.IntegerField()
    question_text = serializers.CharField()
    question_type = serializers.CharField()
    options = serializers.DictField(child=serializers.CharField())
    correct_answers = serializers.ListField(child=serializers.CharField())
    marks = serializers.DecimalField(max_digits=6, decimal_places=2)
    topic = serializers.CharField(allow_blank=True)
    difficulty = serializers.CharField(allow_blank=True)
    is_valid = serializers.BooleanField()
    errors = serializers.ListField(child=serializers.DictField(), default=list)


class ImportBatchPreviewSerializer(serializers.ModelSerializer):
    parsed_questions = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()

    class Meta:
        model = ImportBatch
        fields = [
            'id', 'subject', 'file_name', 'source_type',
            'total_questions', 'valid_questions', 'invalid_questions',
            'duplicate_questions', 'status', 'created_at',
            'parsed_questions', 'summary'
        ]
        read_only_fields = fields

    def get_parsed_questions(self, obj):
        preview_data = obj.preview_data or {}
        return preview_data.get('questions', [])

    def get_summary(self, obj):
        preview_data = obj.preview_data or {}
        questions = preview_data.get('questions', [])
        valid = [q for q in questions if q.get('is_valid', False)]
        invalid = [q for q in questions if not q.get('is_valid', False)]
        return {
            'total': len(questions),
            'valid': len(valid),
            'invalid': len(invalid),
            'duplicates': len([q for q in valid if q.get('is_duplicate', False)])
        }


class ImportBatchConfirmSerializer(serializers.Serializer):
    import_batch_id = serializers.UUIDField()

    def validate_import_batch_id(self, value):
        request = self.context.get('request')
        try:
            import_batch = ImportBatch.objects.get(
                id=value,
                lecturer=request.user,
                status='pending'
            )
            if import_batch.is_expired:
                raise serializers.ValidationError('Import batch has expired.')
        except ImportBatch.DoesNotExist:
            raise serializers.ValidationError('Import batch not found or not available for confirmation.')
        return value


class QuestionBulkActionSerializer(serializers.Serializer):
    question_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=100
    )
    action = serializers.ChoiceField(choices=['delete', 'activate', 'deactivate'])