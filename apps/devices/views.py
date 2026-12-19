from django.db.models import Avg, Count, Max, Sum
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.devices.models import DeviceTelemetry
from apps.devices.serializers import DeviceTelemetrySerializer, TelemetrySummarySerializer
from apps.training_sessions.models import FitnessSession
from apps.users.models import User


class DeviceTelemetryViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Ingest and inspect sample fitness device telemetry."""

    queryset = DeviceTelemetry.objects.select_related(
        "session", "session__client__user", "session__trainer__user"
    ).all()
    serializer_class = DeviceTelemetrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["device_id", "session"]
    ordering_fields = ["recorded_at", "intensity", "temperature_c"]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.role == User.Role.CLIENT and not user.is_superuser:
            return qs.filter(session__client__user=user)
        if user.role == User.Role.TRAINER and not user.is_superuser:
            return qs.filter(session__trainer__user=user)
        return qs

    def create(self, request, *args, **kwargs) -> Response:
        """Accept either a single telemetry object or a list of telemetry readings."""
        many = isinstance(request.data, list)
        serializer = self.get_serializer(data=request.data, many=many)
        serializer.is_valid(raise_exception=True)

        items = serializer.validated_data if many else [serializer.validated_data]
        user = request.user
        for item in items:
            session = item["session"]
            if user.role == User.Role.CLIENT and session.client.user_id != user.id:
                raise PermissionDenied("Clients can only submit telemetry for their own sessions.")
            if user.role == User.Role.TRAINER and session.trainer.user_id != user.id:
                raise PermissionDenied("Trainers can only submit telemetry for their own sessions.")

        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(responses=TelemetrySummarySerializer)
    @action(
        detail=False,
        methods=["get"],
        url_path="session-summary/(?P<session_id>[^/.]+)",
    )
    def session_summary(self, request, session_id: str) -> Response:
        """Return aggregated telemetry metrics for a specific session."""
        session = get_object_or_404(FitnessSession, pk=session_id)
        agg = self.get_queryset().filter(session=session).aggregate(
            reading_count=Count("id"),
            total_duration_seconds=Sum("duration_seconds"),
            avg_intensity=Avg("intensity"),
            avg_temperature_c=Avg("temperature_c"),
            max_temperature_c=Max("temperature_c"),
        )
        data = {
            "session_id": session.id,
            "reading_count": agg["reading_count"] or 0,
            "total_duration_seconds": agg["total_duration_seconds"] or 0,
            "avg_intensity": round(float(agg["avg_intensity"]), 2)
            if agg["avg_intensity"] is not None
            else None,
            "avg_temperature_c": round(float(agg["avg_temperature_c"]), 2)
            if agg["avg_temperature_c"] is not None
            else None,
            "max_temperature_c": round(float(agg["max_temperature_c"]), 2)
            if agg["max_temperature_c"] is not None
            else None,
        }
        return Response(data, status=status.HTTP_200_OK)
