from rest_framework import serializers
from students.import_models import ImportBatch


class ImportPreviewRowSerializer(serializers.Serializer):
    row_number = serializers.IntegerField()
    full_name = serializers.CharField()
    matric_number = serializers.CharField()
    department = serializers.CharField()
    level = serializers.IntegerField()
    programme = serializers.CharField(allow_blank=True, required=False)
    academic_session = serializers.CharField()
    campus = serializers.CharField(allow_blank=True, required=False)
    is_valid = serializers.BooleanField()
    errors = serializers.ListField(child=serializers.CharField(), required=False)


class ImportPreviewResponseSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()
    file_name = serializers.CharField()
    total_rows = serializers.IntegerField()
    valid_rows = serializers.IntegerField()
    invalid_rows = serializers.IntegerField()
    duplicate_rows = serializers.IntegerField()
    rows = ImportPreviewRowSerializer(many=True)


class ImportConfirmSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()


class ImportCancelSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()


class ImportBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportBatch
        fields = [
            'id', 'file_name', 'status', 'total_rows', 'valid_rows',
            'invalid_rows', 'duplicate_rows', 'created_at', 'expires_at', 'confirmed_at'
        ]
        read_only_fields = fields