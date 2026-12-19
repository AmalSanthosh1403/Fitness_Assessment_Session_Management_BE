from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.users.models import User


class IsAdminRole(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == User.Role.ADMIN or request.user.is_superuser)
        )


class IsTrainerOrAdmin(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.role in (User.Role.ADMIN, User.Role.TRAINER)
                or request.user.is_superuser
            )
        )


class IsReadOnlyOrTrainerAdmin(BasePermission):
    """Allow authenticated reads; allow writes only for Trainers or Admins."""

    def has_permission(self, request, view) -> bool:
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return (
            request.user.role in (User.Role.ADMIN, User.Role.TRAINER)
            or request.user.is_superuser
        )
