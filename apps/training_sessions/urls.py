from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.training_sessions.views import FitnessSessionViewSet

router = DefaultRouter()
router.register("sessions", FitnessSessionViewSet, basename="session")

urlpatterns = [
    path("", include(router.urls)),
]
