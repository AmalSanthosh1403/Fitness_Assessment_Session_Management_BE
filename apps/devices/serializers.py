from rest_framework import serializers

from apps.devices.models import DeviceTelemetry
from apps.training_sessions.models import FitnessSession


class DeviceTelemetrySerializer(serializers.ModelSerializer):
    session_id = serializers.PrimaryKeyRelatedField(
        source="session", queryset=FitnessSession.objects.all()
    )

    class Meta:
        model = DeviceTelemetry
        fields = [
            "id",
            "device_id",
            "session_id",
            "intensity",
            "duration_seconds",
            "temperature_c",
            "recorded_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_session_id(self, session: FitnessSession) -> FitnessSession:
        if session.status == FitnessSession.Status.CANCELLED:
            raise serializers.ValidationError(
                "Cannot record device telemetry for a cancelled session."
            )
        return session

    def validate_intensity(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Intensity must be between 0 and 100.")
        return value

    def validate_duration_seconds(self, value: int) -> int:
        if value <= 0:
            raise serializers.ValidationError("duration_seconds must be greater than 0.")
        return value

    def validate_temperature_c(self, value):
        if not (-20 <= value <= 80):
            raise serializers.ValidationError("temperature_c must be between -20 and 80 °C.")
        return value


class TelemetrySummarySerializer(serializers.Serializer):
    session_id = serializers.UUIDField()
    reading_count = serializers.IntegerField()
    total_duration_seconds = serializers.IntegerField()
    avg_intensity = serializers.FloatField(allow_null=True)
    avg_temperature_c = serializers.FloatField(allow_null=True)
    max_temperature_c = serializers.FloatField(allow_null=True)
