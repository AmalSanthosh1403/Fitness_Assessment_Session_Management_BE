from rest_framework import serializers

from apps.training_sessions.models import FitnessSession
from apps.training_sessions.services import book_session, update_session
from apps.users.models import ClientProfile, User


class FitnessSessionSerializer(serializers.ModelSerializer):
    client = serializers.PrimaryKeyRelatedField(
        queryset=ClientProfile.objects.all(), required=False
    )

    class Meta:
        model = FitnessSession
        fields = [
            "id",
            "client",
            "trainer",
            "title",
            "session_type",
            "scheduled_start",
            "scheduled_end",
            "status",
            "cancellation_reason",
            "cancelled_at",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "cancellation_reason", "cancelled_at", "created_at", "updated_at"]

    def validate(self, attrs: dict) -> dict:
        request = self.context.get("request")
        if self.instance is None and "client" not in attrs:
            if request and request.user.role == User.Role.CLIENT:
                attrs["client"] = request.user.client_profile
            else:
                raise serializers.ValidationError({"client": "This field is required."})
        return attrs

    def create(self, validated_data: dict) -> FitnessSession:
        return book_session(**validated_data)

    def update(self, instance: FitnessSession, validated_data: dict) -> FitnessSession:
        return update_session(instance, **validated_data)


class SessionCancelSerializer(serializers.Serializer):
    cancellation_reason = serializers.CharField(required=False, allow_blank=True, default="")
