from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.devices.views import DeviceTelemetryViewSet

router = DefaultRouter()
router.register("telemetry", DeviceTelemetryViewSet, basename="telemetry")

urlpatterns = [
    path("", include(router.urls)),
]
