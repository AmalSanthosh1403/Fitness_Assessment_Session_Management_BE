import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.users.models import ClientProfile, TrainerProfile, User


@pytest.mark.django_db
def test_create_assessment_auto_calculates_bmi_and_enforces_roles():
    trainer_user = User.objects.create_user(
        username="trainer_bmi",
        email="tbmi@example.com",
        password="StrongPassword123!",
        role=User.Role.TRAINER,
    )
    trainer = TrainerProfile.objects.create(user=trainer_user)

    client_user = User.objects.create_user(
        username="client_bmi",
        email="cbmi@example.com",
        password="StrongPassword123!",
        role=User.Role.CLIENT,
    )
    client = ClientProfile.objects.create(user=client_user, height_cm="180.00")

    api = APIClient()

    # Client cannot create assessment
    api.force_authenticate(user=client_user)
    forbidden = api.post(
        "/api/v1/assessments/",
        {
            "client": client.id,
            "trainer": trainer.id,
            "weight_kg": "81.00",
            "height_cm": "180.00",
        },
        format="json",
    )
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN

    # Trainer creates assessment -> BMI auto-calculated (81 / 1.8^2 = 25.00)
    api.force_authenticate(user=trainer_user)
    resp = api.post(
        "/api/v1/assessments/",
        {
            "client": client.id,
            "trainer": trainer.id,
            "weight_kg": "81.00",
            "height_cm": "180.00",
            "body_fat_percentage": "18.50",
            "muscle_mass_kg": "36.20",
            "resting_heart_rate": 62,
            "blood_pressure_systolic": 118,
            "blood_pressure_diastolic": 76,
            "notes": "Good baseline fitness.",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    assert resp.data["bmi"] == "25.00"
    assert resp.data["bmi_category"] == "Overweight"
