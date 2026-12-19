from datetime import datetime, timedelta
from datetime import timezone as dt_timezone

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.training_sessions.models import FitnessSession
from apps.users.models import ClientProfile, TrainerProfile, User


@pytest.mark.django_db
def test_device_telemetry_ingestion_and_summary():
    trainer_user = User.objects.create_user(
        username="trainer_dev",
        email="tdev@example.com",
        password="StrongPassword123!",
        role=User.Role.TRAINER,
    )
    trainer = TrainerProfile.objects.create(user=trainer_user)

    client_user = User.objects.create_user(
        username="client_dev",
        email="cdev@example.com",
        password="StrongPassword123!",
        role=User.Role.CLIENT,
    )
    client = ClientProfile.objects.create(user=client_user)

    start = datetime.now(dt_timezone.utc) + timedelta(days=1)
    session = FitnessSession.objects.create(
        client=client,
        trainer=trainer,
        title="Cardio Telemetry Test",
        scheduled_start=start,
        scheduled_end=start + timedelta(hours=1),
    )

    api = APIClient()
    api.force_authenticate(user=client_user)

    # Batch ingestion
    resp = api.post(
        "/api/v1/telemetry/",
        [
            {
                "device_id": "FIT-BAND-001",
                "session_id": str(session.id),
                "intensity": "75.00",
                "duration_seconds": 300,
                "temperature_c": "36.80",
            },
            {
                "device_id": "FIT-BAND-001",
                "session_id": str(session.id),
                "intensity": "85.00",
                "duration_seconds": 600,
                "temperature_c": "37.40",
            },
        ],
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    assert len(resp.data) == 2

    summary_resp = api.get(f"/api/v1/telemetry/session-summary/{session.id}/")
    assert summary_resp.status_code == status.HTTP_200_OK
    assert summary_resp.data["reading_count"] == 2
    assert summary_resp.data["total_duration_seconds"] == 900
    assert summary_resp.data["avg_intensity"] == 80.0
    assert summary_resp.data["max_temperature_c"] == 37.4

    # Cancelled session rejects telemetry
    session.status = FitnessSession.Status.CANCELLED
    session.save(update_fields=["status"])
    bad_resp = api.post(
        "/api/v1/telemetry/",
        {
            "device_id": "FIT-BAND-001",
            "session_id": str(session.id),
            "intensity": "60.00",
            "duration_seconds": 120,
            "temperature_c": "36.50",
        },
        format="json",
    )
    assert bad_resp.status_code == status.HTTP_400_BAD_REQUEST
