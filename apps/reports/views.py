from django.db import transaction
from django.http import FileResponse
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.reports.models import AssessmentReport
from apps.reports.serializers import AssessmentReportSerializer
from apps.reports.tasks import generate_report_pdf_task
from apps.users.models import User


class AssessmentReportViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Trigger background PDF generation, poll report status, and download PDFs."""

    queryset = AssessmentReport.objects.select_related(
        "assessment", "assessment__client__user", "assessment__trainer__user", "requested_by"
    ).all()
    serializer_class = AssessmentReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "assessment"]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.role == User.Role.CLIENT and not user.is_superuser:
            return qs.filter(assessment__client__user=user)
        if user.role == User.Role.TRAINER and not user.is_superuser:
            return qs.filter(assessment__trainer__user=user)
        return qs

    def create(self, request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assessment = serializer.validated_data["assessment"]

        user = request.user
        if user.role == User.Role.CLIENT and assessment.client.user_id != user.id:
            raise PermissionDenied("Clients can only generate reports for their own assessments.")
        if user.role == User.Role.TRAINER and assessment.trainer.user_id != user.id:
            raise PermissionDenied("Trainers can only generate reports for their own assessments.")

        with transaction.atomic():
            report = serializer.save(
                requested_by=user,
                status=AssessmentReport.Status.PENDING,
            )
            transaction.on_commit(lambda: generate_report_pdf_task.delay(str(report.id)))

        report.refresh_from_db()
        return Response(self.get_serializer(report).data, status=status.HTTP_202_ACCEPTED)

    @extend_schema(responses={(200, "application/pdf"): OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        """Download the generated PDF report when status is COMPLETED."""
        report = self.get_object()
        if report.status != AssessmentReport.Status.COMPLETED or not report.file:
            return Response(
                {
                    "detail": "Report PDF is not ready for download.",
                    "status": report.status,
                    "error_message": report.error_message,
                },
                status=status.HTTP_409_CONFLICT,
            )

        return FileResponse(
            report.file.open("rb"),
            as_attachment=True,
            filename=f"fitness_assessment_{report.assessment_id}.pdf",
            content_type="application/pdf",
        )
