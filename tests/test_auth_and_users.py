from datetime import time

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.users.models import TrainerAvailability, User


@pytest.mark.django_db
def test_register_login_and_me():
    client = APIClient()

    register_resp = client.post(
        "/api/v1/auth/register/",
        {
            "username": "alice_client",
            "email": "alice@example.com",
            "password": "StrongPassword123!",
            "first_name": "Alice",
            "last_name": "Smith",
            "role": "CLIENT",
            "height_cm": "168.00",
        },
        format="json",
    )
    assert register_resp.status_code == status.HTTP_201_CREATED
    assert User.objects.filter(username="alice_client", role=User.Role.CLIENT).exists()

    token_resp = client.post(
        "/api/v1/auth/token/",
        {"username": "alice_client", "password": "StrongPassword123!"},
        format="json",
    )
    assert token_resp.status_code == status.HTTP_200_OK
    access = token_resp.data["access"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_resp = client.get("/api/v1/auth/me/")
    assert me_resp.status_code == status.HTTP_200_OK
    assert me_resp.data["role"] == "CLIENT"
    assert me_resp.data["client_profile_id"] is not None


@pytest.mark.django_db
def test_trainer_availability_overlap_rejected():
    trainer_user = User.objects.create_user(
        username="trainer1",
        email="trainer1@example.com",
        password="StrongPassword123!",
        role=User.Role.TRAINER,
    )
    from apps.users.models import TrainerProfile

    trainer = TrainerProfile.objects.create(user=trainer_user, specialization="Strength")
    TrainerAvailability.objects.create(
        trainer=trainer,
        day_of_week=0,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    api = APIClient()
    api.force_authenticate(user=trainer_user)
    resp = api.post(
        "/api/v1/availability/",
        {
            "trainer": trainer.id,
            "day_of_week": 0,
            "start_time": "11:00:00",
            "end_time": "13:00:00",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST
