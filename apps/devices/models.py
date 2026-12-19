import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.training_sessions.models import FitnessSession


class DeviceTelemetry(models.Model):
    """Stores fitness device telemetry readings linked to a fitness session."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id = models.CharField(max_length=64, db_index=True)
    session = models.ForeignKey(
        FitnessSession, on_delete=models.CASCADE, related_name="telemetry_records"
    )
    intensity = models.DecimalField(max_digits=5, decimal_places=2)
    duration_seconds = models.PositiveIntegerField()
    temperature_c = models.DecimalField(max_digits=5, decimal_places=2)
    recorded_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]
        verbose_name_plural = "Device telemetry records"
        constraints = [
            models.CheckConstraint(
                condition=Q(intensity__gte=0) & Q(intensity__lte=100),
                name="telemetry_intensity_0_to_100",
            ),
            models.CheckConstraint(
                condition=Q(duration_seconds__gt=0),
                name="telemetry_duration_gt_0",
            ),
            models.CheckConstraint(
                condition=Q(temperature_c__gte=-20) & Q(temperature_c__lte=80),
                name="telemetry_temperature_range",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.device_id} | Session {self.session_id} | Intensity {self.intensity}"
