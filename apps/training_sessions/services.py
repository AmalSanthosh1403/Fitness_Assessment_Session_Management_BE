from datetime import datetime
from datetime import timezone as dt_timezone

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.training_sessions.models import FitnessSession
from apps.users.models import ClientProfile, TrainerAvailability, TrainerProfile


def _validate_session_slot(
    *,
    trainer: TrainerProfile,
    client: ClientProfile,
    scheduled_start: datetime,
    scheduled_end: datetime,
    exclude_session_id=None,
    require_future: bool = True,
) -> None:
    if not trainer.is_active:
        raise ValidationError({"trainer": "Selected trainer is currently inactive."})

    if scheduled_end <= scheduled_start:
        raise ValidationError({"scheduled_end": "scheduled_end must be after scheduled_start."})

    if require_future and scheduled_start < timezone.now():
        raise ValidationError({"scheduled_start": "Cannot schedule a session in the past."})

    start_utc = scheduled_start.astimezone(dt_timezone.utc)
    end_utc = scheduled_end.astimezone(dt_timezone.utc)

    if start_utc.date() != end_utc.date():
        raise ValidationError(
            "Sessions must start and end on the same UTC calendar day."
        )

    weekday = start_utc.weekday()
    start_time = start_utc.time().replace(tzinfo=None)
    end_time = end_utc.time().replace(tzinfo=None)

    is_available = TrainerAvailability.objects.filter(
        trainer=trainer,
        day_of_week=weekday,
        is_active=True,
        start_time__lte=start_time,
        end_time__gte=end_time,
    ).exists()
    if not is_available:
        raise ValidationError(
            "Trainer is not available during the requested day/time window."
        )

    trainer_overlap = FitnessSession.objects.filter(
        trainer=trainer,
        status=FitnessSession.Status.SCHEDULED,
        scheduled_start__lt=scheduled_end,
        scheduled_end__gt=scheduled_start,
    )
    client_overlap = FitnessSession.objects.filter(
        client=client,
        status=FitnessSession.Status.SCHEDULED,
        scheduled_start__lt=scheduled_end,
        scheduled_end__gt=scheduled_start,
    )
    if exclude_session_id:
        trainer_overlap = trainer_overlap.exclude(pk=exclude_session_id)
        client_overlap = client_overlap.exclude(pk=exclude_session_id)

    if trainer_overlap.exists():
        raise ValidationError(
            {"scheduled_start": "Trainer already has an overlapping scheduled session."}
        )
    if client_overlap.exists():
        raise ValidationError(
            {"scheduled_start": "Client already has an overlapping scheduled session."}
        )


@transaction.atomic
def book_session(**validated_data) -> FitnessSession:
    """Book a session atomically with row-level lock on the trainer."""
    trainer = TrainerProfile.objects.select_for_update().get(pk=validated_data["trainer"].pk)
    _validate_session_slot(
        trainer=trainer,
        client=validated_data["client"],
        scheduled_start=validated_data["scheduled_start"],
        scheduled_end=validated_data["scheduled_end"],
        require_future=True,
    )
    return FitnessSession.objects.create(**validated_data)


@transaction.atomic
def update_session(instance: FitnessSession, **validated_data) -> FitnessSession:
    """Reschedule or update session details atomically."""
    if instance.status == FitnessSession.Status.CANCELLED:
        raise ValidationError("Cancelled sessions cannot be updated.")

    trainer = validated_data.get("trainer", instance.trainer)
    trainer = TrainerProfile.objects.select_for_update().get(pk=trainer.pk)
    client = validated_data.get("client", instance.client)
    scheduled_start = validated_data.get("scheduled_start", instance.scheduled_start)
    scheduled_end = validated_data.get("scheduled_end", instance.scheduled_end)
    status = validated_data.get("status", instance.status)

    schedule_changed = (
        scheduled_start != instance.scheduled_start
        or scheduled_end != instance.scheduled_end
        or trainer.pk != instance.trainer_id
        or client.pk != instance.client_id
    )

    if status == FitnessSession.Status.SCHEDULED and schedule_changed:
        _validate_session_slot(
            trainer=trainer,
            client=client,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_end,
            exclude_session_id=instance.pk,
            require_future=True,
        )

    for attr, value in validated_data.items():
        setattr(instance, attr, value)
    instance.save()
    return instance


@transaction.atomic
def cancel_session(instance: FitnessSession, reason: str = "") -> FitnessSession:
    """Cancel a scheduled session."""
    session = FitnessSession.objects.select_for_update().get(pk=instance.pk)
    if session.status != FitnessSession.Status.SCHEDULED:
        raise ValidationError(
            f"Only scheduled sessions can be cancelled (current status: {session.status})."
        )
    session.status = FitnessSession.Status.CANCELLED
    session.cancellation_reason = reason
    session.cancelled_at = timezone.now()
    session.save(update_fields=["status", "cancellation_reason", "cancelled_at", "updated_at"])
    return session
