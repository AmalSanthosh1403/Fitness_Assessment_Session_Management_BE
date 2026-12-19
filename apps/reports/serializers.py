from rest_framework import serializers

from apps.reports.models import AssessmentReport


class AssessmentReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentReport
        fields = [
            "id",
            "assessment",
            "requested_by",
            "status",
            "file",
            "celery_task_id",
            "error_message",
            "created_at",
            "updated_at",
            "completed_at",
        ]
        read_only_fields = [
            "id",
            "requested_by",
            "status",
            "file",
            "celery_task_id",
            "error_message",
            "created_at",
            "updated_at",
            "completed_at",
        ]
