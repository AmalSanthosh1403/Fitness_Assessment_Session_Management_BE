import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.training_sessions.models import FitnessSession
from apps.users.models import ClientProfile, TrainerProfile


class FitnessAssessment(models.Model):
    """Stores a client's physical fitness measurements and metrics."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(
        ClientProfile, on_delete=models.PROTECT, related_name="assessments"
    )
    trainer = models.ForeignKey(
        TrainerProfile, on_delete=models.PROTECT, related_name="assessments"
    )
    session = models.OneToOneField(
        FitnessSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assessment",
    )
    assessed_at = models.DateTimeField(default=timezone.now)

    # Core fitness metrics
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    height_cm = models.DecimalField(max_digits=5, decimal_places=2)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, blank=True)
    body_fat_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    muscle_mass_kg = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    resting_heart_rate = models.PositiveIntegerField(null=True, blank=True)
    blood_pressure_systolic = models.PositiveIntegerField(null=True, blank=True)
    blood_pressure_diastolic = models.PositiveIntegerField(null=True, blank=True)
    vo2_max = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-assessed_at"]
        constraints = [
            models.CheckConstraint(condition=Q(weight_kg__gt=0), name="assessment_weight_gt_0"),
            models.CheckConstraint(condition=Q(height_cm__gt=0), name="assessment_height_gt_0"),
            models.CheckConstraint(condition=Q(bmi__gt=0), name="assessment_bmi_gt_0"),
            models.CheckConstraint(
                condition=Q(body_fat_percentage__isnull=True)
                | (Q(body_fat_percentage__gte=0) & Q(body_fat_percentage__lte=100)),
                name="assessment_body_fat_range",
            ),
            models.CheckConstraint(
                condition=Q(muscle_mass_kg__isnull=True) | Q(muscle_mass_kg__gt=0),
                name="assessment_muscle_mass_gt_0",
            ),
        ]

    @staticmethod
    def calculate_bmi(
        weight_kg: Decimal | str | float, height_cm: Decimal | str | float
    ) -> Decimal:
        weight = Decimal(str(weight_kg))
        height_m = Decimal(str(height_cm)) / Decimal("100")
        raw_bmi = weight / (height_m * height_m)
        return raw_bmi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @property
    def bmi_category(self) -> str:
        if self.bmi < Decimal("18.5"):
            return "Underweight"
        if self.bmi < Decimal("25.0"):
            return "Normal"
        if self.bmi < Decimal("30.0"):
            return "Overweight"
        return "Obese"

    def save(self, *args, **kwargs) -> None:
        if self.bmi is None and self.weight_kg and self.height_cm:
            self.bmi = self.calculate_bmi(self.weight_kg, self.height_cm)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Assessment {self.id} | {self.client} ({self.assessed_at.date()})"
