from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.users.views import (
    ClientProfileViewSet,
    MeView,
    RegisterView,
    TrainerAvailabilityViewSet,
    TrainerProfileViewSet,
)

router = DefaultRouter()
router.register("trainers", TrainerProfileViewSet, basename="trainer")
router.register("clients", ClientProfileViewSet, basename="client")
router.register("availability", TrainerAvailabilityViewSet, basename="availability")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("", include(router.urls)),
]
