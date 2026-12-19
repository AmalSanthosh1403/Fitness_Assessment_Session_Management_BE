from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.training_sessions.models import FitnessSession
from apps.training_sessions.serializers import FitnessSessionSerializer, SessionCancelSerializer
from apps.training_sessions.services import cancel_session
from apps.users.models import User


class FitnessSessionViewSet(viewsets.ModelViewSet):
    queryset = FitnessSession.objects.select_related(
        "client", "client__user", "trainer", "trainer__user"
    ).all()
    serializer_class = FitnessSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "session_type", "trainer", "client"]
    ordering_fields = ["scheduled_start", "created_at"]
    search_fields = ["title", "notes"]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.role == User.Role.CLIENT and not user.is_superuser:
            return qs.filter(client__user=user)
        if user.role == User.Role.TRAINER and not user.is_superuser:
            return qs.filter(trainer__user=user)
        return qs

    def perform_create(self, serializer) -> None:
        user = self.request.user
        if user.role == User.Role.CLIENT and not user.is_superuser:
            client = serializer.validated_data.get("client")
            if client and client.user_id != user.id:
                raise PermissionDenied("Clients can only book sessions for themselves.")
        elif user.role == User.Role.TRAINER and not user.is_superuser:
            if serializer.validated_data["trainer"].user_id != user.id:
                raise PermissionDenied("Trainers can only create sessions for themselves.")
        serializer.save()

    def perform_update(self, serializer) -> None:
        user = self.request.user
        if user.role == User.Role.CLIENT and not user.is_superuser:
            if serializer.validated_data.get("status") == FitnessSession.Status.COMPLETED:
                raise PermissionDenied("Clients cannot mark sessions as completed.")
            client = serializer.validated_data.get("client")
            if client and client.user_id != user.id:
                raise PermissionDenied("Clients cannot reassign a session to another client.")
        serializer.save()

    @action(detail=True, methods=["post"], serializer_class=SessionCancelSerializer)
    def cancel(self, request, pk=None) -> Response:
        """Cancel a scheduled session."""
        session = self.get_object()
        serializer = SessionCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = cancel_session(
            session, reason=serializer.validated_data.get("cancellation_reason", "")
        )
        return Response(FitnessSessionSerializer(updated).data, status=status.HTTP_200_OK)
