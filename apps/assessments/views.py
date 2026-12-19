from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from apps.assessments.models import FitnessAssessment
from apps.assessments.serializers import FitnessAssessmentSerializer
from apps.users.models import User
from apps.users.permissions import IsReadOnlyOrTrainerAdmin


class FitnessAssessmentViewSet(viewsets.ModelViewSet):
    queryset = FitnessAssessment.objects.select_related(
        "client", "client__user", "trainer", "trainer__user", "session"
    ).all()
    serializer_class = FitnessAssessmentSerializer
    permission_classes = [IsReadOnlyOrTrainerAdmin]
    filterset_fields = ["client", "trainer", "session"]
    ordering_fields = ["assessed_at", "bmi", "weight_kg"]
    search_fields = ["client__user__username", "notes"]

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
        if user.role == User.Role.TRAINER and not user.is_superuser:
            if serializer.validated_data["trainer"].user_id != user.id:
                raise PermissionDenied("Trainers can only record assessments under their profile.")
        serializer.save()
