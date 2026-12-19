from datetime import datetime, time, timedelta
from datetime import timezone as dt_timezone

import pytest
from django.db import IntegrityError
from rest_framework import status
from rest_framework.test import APIClient

from apps.training_sessions.models import FitnessSession
from apps.users.models import ClientProfile, TrainerAvailability, TrainerProfile, User


def _next_monday_at(hour: int, minute: int = 0) -> datetime:
    now = datetime.now(dt_timezone.utc)
    days_ahead = (0 - now.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    target_date = (now + timedelta(days=days_ahead)).date()
    return datetime(
        target_date.year, target_date.month, target_date.day, hour, minute, tzinfo=dt_timezone.utc
    )


@pytest.fixture
def session_actors():
    trainer_user = User.objects.create_user(
        username="coach_dan",
        email="dan@example.com",
        password="StrongPassword123!",
        role=User.Role.TRAINER,
    )
    trainer = TrainerProfile.objects.create(user=trainer_user, specialization="HIIT")
    # Available Mondays 09:00 - 13:00 UTC
    TrainerAvailability.objects.create(
        trainer=trainer,
        day_of_week=0,
        start_time=time(9, 0),
        end_time=time(13, 0),
    )

    client1_user = User.objects.create_user(
        username="client_one",
        email="c1@example.com",
        password="StrongPassword123!",
        role=User.Role.CLIENT,
    )
    client1 = ClientProfile.objects.create(user=client1_user, height_cm="175.00")

    client2_user = User.objects.create_user(
        username="client_two",
        email="c2@example.com",
        password="StrongPassword123!",
        role=User.Role.CLIENT,
    )
    client2 = ClientProfile.objects.create(user=client2_user, height_cm="170.00")

    return trainer, client1, client2


@pytest.mark.django_db
def test_book_session_validates_availability_and_prevents_double_booking(session_actors):
    trainer, client1, client2 = session_actors
    api = APIClient()
    api.force_authenticate(user=client1.user)

    start = _next_monday_at(10, 0)
    end = _next_monday_at(11, 0)

    # 1. Valid booking within trainer's Monday 09:00-13:00 window
    resp = api.post(
        "/api/v1/sessions/",
        {
            "trainer": trainer.id,
            "title": "Morning Assessment",
            "session_type": "ASSESSMENT",
            "scheduled_start": start.isoformat(),
            "scheduled_end": end.isoformat(),
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    session_id = resp.data["id"]

    # 2. Booking outside trainer availability (15:00-16:00) fails
    outside_resp = api.post(
        "/api/v1/sessions/",
        {
            "trainer": trainer.id,
            "title": "Outside Window",
            "scheduled_start": _next_monday_at(15, 0).isoformat(),
            "scheduled_end": _next_monday_at(16, 0).isoformat(),
        },
        format="json",
    )
    assert outside_resp.status_code == status.HTTP_400_BAD_REQUEST

    # 3. Overlapping booking for a second client with the same trainer fails
    api.force_authenticate(user=client2.user)
    overlap_resp = api.post(
        "/api/v1/sessions/",
        {
            "trainer": trainer.id,
            "title": "Double Booking Attempt",
            "scheduled_start": _next_monday_at(10, 30).isoformat(),
            "scheduled_end": _next_monday_at(11, 30).isoformat(),
        },
        format="json",
    )
    assert overlap_resp.status_code == status.HTTP_400_BAD_REQUEST

    # 4. Cancelling the first session frees the slot for client2
    api.force_authenticate(user=client1.user)
    cancel_resp = api.post(
        f"/api/v1/sessions/{session_id}/cancel/",
        {"cancellation_reason": "Schedule conflict"},
        format="json",
    )
    assert cancel_resp.status_code == status.HTTP_200_OK
    assert cancel_resp.data["status"] == "CANCELLED"

    api.force_authenticate(user=client2.user)
    rebook_resp = api.post(
        "/api/v1/sessions/",
        {
            "trainer": trainer.id,
            "title": "Rebooked Slot",
            "scheduled_start": start.isoformat(),
            "scheduled_end": end.isoformat(),
        },
        format="json",
    )
    assert rebook_resp.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
def test_postgres_exclusion_constraint_blocks_concurrent_insert(session_actors):
    trainer, client1, client2 = session_actors
    start = _next_monday_at(9, 0)
    end = _next_monday_at(10, 0)

    FitnessSession.objects.create(
        client=client1,
        trainer=trainer,
        title="First Direct Insert",
        scheduled_start=start,
        scheduled_end=end,
    )

    with pytest.raises(IntegrityError):
        FitnessSession.objects.create(
            client=client2,
            trainer=trainer,
            title="Overlapping Direct Insert",
            scheduled_start=start + timedelta(minutes=30),
            scheduled_end=end + timedelta(minutes=30),
        )
