from datetime import datetime, time, timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.assessments.models import FitnessAssessment
from apps.devices.models import DeviceTelemetry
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


class Command(BaseCommand):
    help = "Seed sample users, trainer availability, sessions, assessment, and telemetry data."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        # 1. Demo Admin
        admin_user, created = User.objects.get_or_create(
            username="admin_demo",
            defaults={
                "email": "admin.demo@example.com",
                "first_name": "System",
                "last_name": "Admin",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("DemoPass123!")
            admin_user.save(update_fields=["password"])

        # 2. Demo Trainer + Availability (Mon-Fri 09:00-17:00 UTC)
        trainer_user, created = User.objects.get_or_create(
            username="trainer_demo",
            defaults={
                "email": "trainer.demo@example.com",
                "first_name": "Maya",
                "last_name": "Nair",
                "role": User.Role.TRAINER,
                "phone_number": "+91-9000000001",
            },
        )
        if created:
            trainer_user.set_password("DemoPass123!")
            trainer_user.save(update_fields=["password"])

        trainer_profile, _ = TrainerProfile.objects.get_or_create(
            user=trainer_user,
            defaults={
                "specialization": "Strength & Conditioning",
                "experience_years": 5,
                "bio": "Certified strength and mobility coach.",
                "is_active": True,
            },
        )

        for weekday in range(5):  # Monday (0) through Friday (4)
            TrainerAvailability.objects.get_or_create(
                trainer=trainer_profile,
                day_of_week=weekday,
                start_time=time(9, 0),
                end_time=time(17, 0),
                defaults={"is_active": True},
            )

        # 3. Demo Client
        client_user, created = User.objects.get_or_create(
            username="client_demo",
            defaults={
                "email": "client.demo@example.com",
                "first_name": "Rohan",
                "last_name": "Menon",
                "role": User.Role.CLIENT,
                "phone_number": "+91-9000000002",
            },
        )
        if created:
            client_user.set_password("DemoPass123!")
            client_user.save(update_fields=["password"])

        client_profile, _ = ClientProfile.objects.get_or_create(
            user=client_user,
            defaults={
                "gender": ClientProfile.Gender.MALE,
                "height_cm": Decimal("175.00"),
                "emergency_contact": "Priya Menon (+91-9000000003)",
            },
        )

        # 4. Sample Sessions (1 Completed past assessment session + 1 Scheduled upcoming session)
        now = datetime.now(dt_timezone.utc)
        completed_start = (now - timedelta(days=2)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        completed_end = completed_start + timedelta(hours=1)

        completed_session, _ = FitnessSession.objects.get_or_create(
            client=client_profile,
            trainer=trainer_profile,
            title="Baseline Fitness Assessment",
            defaults={
                "session_type": FitnessSession.SessionType.ASSESSMENT,
                "scheduled_start": completed_start,
                "scheduled_end": completed_end,
                "status": FitnessSession.Status.COMPLETED,
                "notes": "Completed initial baseline measurements.",
            },
        )

        upcoming_start = _next_monday_at(10, 0)
        upcoming_end = _next_monday_at(11, 0)
        FitnessSession.objects.get_or_create(
            client=client_profile,
            trainer=trainer_profile,
            title="Weekly Strength Coaching",
            defaults={
                "session_type": FitnessSession.SessionType.PERSONAL_TRAINING,
                "scheduled_start": upcoming_start,
                "scheduled_end": upcoming_end,
                "status": FitnessSession.Status.SCHEDULED,
                "notes": "Focus on compound lifts and mobility.",
            },
        )

        # 5. Sample Assessment linked to the completed session
        FitnessAssessment.objects.get_or_create(
            session=completed_session,
            defaults={
                "client": client_profile,
                "trainer": trainer_profile,
                "assessed_at": completed_end,
                "weight_kg": Decimal("72.40"),
                "height_cm": Decimal("175.00"),
                "body_fat_percentage": Decimal("16.20"),
                "muscle_mass_kg": Decimal("34.50"),
                "resting_heart_rate": 60,
                "blood_pressure_systolic": 116,
                "blood_pressure_diastolic": 74,
                "vo2_max": Decimal("46.50"),
                "notes": "Balanced body composition and healthy cardiovascular baseline.",
            },
        )

        # 6. Sample Device Telemetry linked to the completed session
        if not DeviceTelemetry.objects.filter(session=completed_session).exists():
            DeviceTelemetry.objects.create(
                device_id="FIT-BAND-001",
                session=completed_session,
                intensity=Decimal("74.50"),
                duration_seconds=900,
                temperature_c=Decimal("36.90"),
                recorded_at=completed_start + timedelta(minutes=15),
            )
            DeviceTelemetry.objects.create(
                device_id="FIT-BAND-001",
                session=completed_session,
                intensity=Decimal("82.00"),
                duration_seconds=900,
                temperature_c=Decimal("37.30"),
                recorded_at=completed_start + timedelta(minutes=30),
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write("Demo accounts (password: DemoPass123!):")
        self.stdout.write("  - admin_demo   (ADMIN)")
        self.stdout.write("  - trainer_demo (TRAINER, Mon-Fri 09:00-17:00 UTC)")
        self.stdout.write("  - client_demo  (CLIENT)")
