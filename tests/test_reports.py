from unittest.mock import patch

import pytest
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.assessments.models import FitnessAssessment
from apps.reports.models import AssessmentReport
from apps.reports.tasks import generate_report_pdf_task
from apps.users.models import ClientProfile, TrainerProfile, User


@pytest.fixture
def sample_assessment(tmp_path):
    trainer_user = User.objects.create_user(
        username="trainer_rep",
        email="trep@example.com",
        password="StrongPassword123!",
        role=User.Role.TRAINER,
        first_name="Maya",
        last_name="Nair",
    )
    trainer = TrainerProfile.objects.create(user=trainer_user, specialization="Rehab")

    client_user = User.objects.create_user(
        username="client_rep",
        email="crep@example.com",
        password="StrongPassword123!",
        role=User.Role.CLIENT,
        first_name="Rohan",
        last_name="Menon",
    )
    client = ClientProfile.objects.create(user=client_user, height_cm="175.00")

    assessment = FitnessAssessment.objects.create(
        client=client,
        trainer=trainer,
        weight_kg="72.00",
        height_cm="175.00",
        body_fat_percentage="16.20",
        muscle_mass_kg="34.50",
        resting_heart_rate=60,
        blood_pressure_systolic=116,
        blood_pressure_diastolic=74,
        notes="Steady progress across cardio and core metrics.",
    )
    return assessment


@pytest.mark.django_db(transaction=True)
def test_report_generation_and_pdf_download(sample_assessment, tmp_path):
    api = APIClient()
    api.force_authenticate(user=sample_assessment.client.user)

    with override_settings(CELERY_TASK_ALWAYS_EAGER=True, MEDIA_ROOT=tmp_path):
        create_resp = api.post(
            "/api/v1/reports/",
            {"assessment": str(sample_assessment.id)},
            format="json",
        )
        assert create_resp.status_code == status.HTTP_202_ACCEPTED
        report_id = create_resp.data["id"]

        status_resp = api.get(f"/api/v1/reports/{report_id}/")
        assert status_resp.status_code == status.HTTP_200_OK
        assert status_resp.data["status"] == "COMPLETED"

        download_resp = api.get(f"/api/v1/reports/{report_id}/download/")
        assert download_resp.status_code == status.HTTP_200_OK
        assert download_resp["Content-Type"] == "application/pdf"
        content = b"".join(download_resp.streaming_content)
        assert content.startswith(b"%PDF-")


@pytest.mark.django_db
def test_report_failure_sets_failed_status_and_blocks_download(sample_assessment):
    report = AssessmentReport.objects.create(
        assessment=sample_assessment,
        requested_by=sample_assessment.client.user,
        status=AssessmentReport.Status.PENDING,
    )

    with patch(
        "apps.reports.tasks.build_assessment_pdf_bytes",
        side_effect=RuntimeError("PDF rendering crash"),
    ):
        with pytest.raises(RuntimeError):
            generate_report_pdf_task(str(report.id))

    report.refresh_from_db()
    assert report.status == AssessmentReport.Status.FAILED
    assert "PDF rendering crash" in report.error_message

    api = APIClient()
    api.force_authenticate(user=sample_assessment.client.user)
    download_resp = api.get(f"/api/v1/reports/{report.id}/download/")
    assert download_resp.status_code == status.HTTP_409_CONFLICT
    assert download_resp.data["status"] == "FAILED"
