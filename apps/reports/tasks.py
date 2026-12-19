from celery import shared_task
from django.core.files.base import ContentFile
from django.db.models import Avg, Count, Max, Sum
from django.utils import timezone

from apps.devices.models import DeviceTelemetry
from apps.reports.models import AssessmentReport
from apps.reports.pdf_generator import build_assessment_pdf_bytes


@shared_task(bind=True)
def generate_report_pdf_task(self, report_id: str) -> str:
    """Generate a PDF file for an AssessmentReport and update its status."""
    report = AssessmentReport.objects.select_related(
        "assessment",
        "assessment__client__user",
        "assessment__trainer__user",
        "assessment__session",
    ).get(pk=report_id)

    report.status = AssessmentReport.Status.PROCESSING
    report.celery_task_id = self.request.id or ""
    report.error_message = ""
    report.save(update_fields=["status", "celery_task_id", "error_message", "updated_at"])

    try:
        telemetry_summary = None
        if report.assessment.session_id:
            agg = DeviceTelemetry.objects.filter(session_id=report.assessment.session_id).aggregate(
                reading_count=Count("id"),
                total_duration_seconds=Sum("duration_seconds"),
                avg_intensity=Avg("intensity"),
                avg_temperature_c=Avg("temperature_c"),
                max_temperature_c=Max("temperature_c"),
            )
            telemetry_summary = {
                "reading_count": agg["reading_count"] or 0,
                "total_duration_seconds": agg["total_duration_seconds"] or 0,
                "avg_intensity": round(float(agg["avg_intensity"]), 2)
                if agg["avg_intensity"] is not None
                else None,
                "avg_temperature_c": round(float(agg["avg_temperature_c"]), 2)
                if agg["avg_temperature_c"] is not None
                else None,
                "max_temperature_c": round(float(agg["max_temperature_c"]), 2)
                if agg["max_temperature_c"] is not None
                else None,
            }

        pdf_bytes = build_assessment_pdf_bytes(report.assessment, telemetry_summary)
        filename = f"assessment_report_{report.id}.pdf"
        report.file.save(filename, ContentFile(pdf_bytes), save=False)
        report.status = AssessmentReport.Status.COMPLETED
        report.completed_at = timezone.now()
        report.save(update_fields=["file", "status", "completed_at", "updated_at"])
        return str(report.id)
    except Exception as exc:
        report.status = AssessmentReport.Status.FAILED
        report.error_message = str(exc)
        report.save(update_fields=["status", "error_message", "updated_at"])
        raise
