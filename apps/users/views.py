from rest_framework import generics, mixins, permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from apps.users.models import ClientProfile, TrainerAvailability, TrainerProfile, User
from apps.users.permissions import IsReadOnlyOrTrainerAdmin
from apps.users.serializers import (
    ClientProfileSerializer,
    RegisterSerializer,
    TrainerAvailabilitySerializer,
    TrainerProfileSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """Register a new Client or Trainer account (auto-creates matching profile)."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    """Return the currently authenticated user's details and profile ID."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self) -> User:
        return self.request.user


class TrainerProfileViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = TrainerProfile.objects.select_related("user").order_by("id")
    serializer_class = TrainerProfileSerializer
    permission_classes = [IsReadOnlyOrTrainerAdmin]
    filterset_fields = ["is_active", "specialization"]
    search_fields = ["user__username", "user__first_name", "user__last_name", "specialization"]

    def perform_update(self, serializer) -> None:
        user = self.request.user
        if user.role == User.Role.TRAINER and serializer.instance.user_id != user.id:
            raise PermissionDenied("Trainers can only update their own profile.")
        serializer.save()

    def perform_destroy(self, instance) -> None:
        user = self.request.user
        if not (user.role == User.Role.ADMIN or user.is_superuser):
            raise PermissionDenied("Only admins can delete trainer profiles.")
        instance.delete()


class ClientProfileViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = ClientProfile.objects.select_related("user").order_by("id")
    serializer_class = ClientProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["user__username", "user__first_name", "user__last_name"]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.role == User.Role.CLIENT and not user.is_superuser:
            return qs.filter(user=user)
        return qs

    def perform_update(self, serializer) -> None:
        user = self.request.user
        if user.role == User.Role.CLIENT and serializer.instance.user_id != user.id:
            raise PermissionDenied("Clients can only update their own profile.")
        serializer.save()

    def perform_destroy(self, instance) -> None:
        user = self.request.user
        if not (user.role == User.Role.ADMIN or user.is_superuser):
            raise PermissionDenied("Only admins can delete client profiles.")
        instance.delete()


class TrainerAvailabilityViewSet(viewsets.ModelViewSet):
    queryset = TrainerAvailability.objects.select_related("trainer", "trainer__user").all()
    serializer_class = TrainerAvailabilitySerializer
    permission_classes = [IsReadOnlyOrTrainerAdmin]
    filterset_fields = ["trainer", "day_of_week", "is_active"]

    def _check_trainer_ownership(self, trainer: TrainerProfile) -> None:
        user = self.request.user
        if user.role == User.Role.TRAINER and trainer.user_id != user.id:
            raise PermissionDenied("Trainers can only manage their own availability.")

    def perform_create(self, serializer) -> None:
        self._check_trainer_ownership(serializer.validated_data["trainer"])
        serializer.save()

    def perform_update(self, serializer) -> None:
        self._check_trainer_ownership(serializer.instance.trainer)
        serializer.save()

    def perform_destroy(self, instance) -> None:
        self._check_trainer_ownership(instance.trainer)
        instance.delete()
