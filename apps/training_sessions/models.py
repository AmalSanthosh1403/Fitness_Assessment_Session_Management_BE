import uuid

from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.db.models import F, Func, Q, Value

from apps.users.models import ClientProfile, TrainerProfile


class FitnessSession(models.Model):
    """Scheduled fitness or assessment session between a client and trainer."""

    class SessionType(models.TextChoices):
        ASSESSMENT = "ASSESSMENT", "Fitness Assessment"
        PERSONAL_TRAINING = "PERSONAL_TRAINING", "Personal Training"
        FOLLOW_UP = "FOLLOW_UP", "Follow-up"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(
        ClientProfile, on_delete=models.PROTECT, related_name="sessions"
    )
    trainer = models.ForeignKey(
        TrainerProfile, on_delete=models.PROTECT, related_name="sessions"
    )
    title = models.CharField(max_length=150, default="Fitness Session")
    session_type = models.CharField(
        max_length=30, choices=SessionType.choices, default=SessionType.PERSONAL_TRAINING
    )
    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    cancellation_reason = models.TextField(blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-scheduled_start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(scheduled_end__gt=F("scheduled_start")),
                name="session_end_after_start",
            ),
            ExclusionConstraint(
                name="prevent_trainer_double_booking",
                expressions=[
                    (F("trainer"), RangeOperators.EQUAL),
                    (
                        Func(
                            F("scheduled_start"),
                            F("scheduled_end"),
                            Value("[)"),
                            function="tstzrange",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=Q(status="SCHEDULED"),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.trainer} / {self.client}) - {self.status}"
