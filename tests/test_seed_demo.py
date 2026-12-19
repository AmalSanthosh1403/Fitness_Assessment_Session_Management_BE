import pytest
from django.core.management import call_command

from apps.assessments.models import FitnessAssessment
from apps.devices.models import DeviceTelemetry
from apps.training_sessions.models import FitnessSession
from apps.users.models import TrainerAvailability, User


@pytest.mark.django_db
def test_seed_demo_is_idempotent():
    call_command("seed_demo")
    call_command("seed_demo")

    assert User.objects.filter(username="admin_demo", role=User.Role.ADMIN).exists()
    assert User.objects.filter(username="trainer_demo", role=User.Role.TRAINER).exists()
    assert User.objects.filter(username="client_demo", role=User.Role.CLIENT).exists()
    assert TrainerAvailability.objects.count() == 5
    assert FitnessSession.objects.count() == 2
    assert FitnessAssessment.objects.count() == 1
    assert DeviceTelemetry.objects.count() == 2
