from django.contrib import admin

from apps.devices.models import DeviceTelemetry


@admin.register(DeviceTelemetry)
class DeviceTelemetryAdmin(admin.ModelAdmin):
    list_display = (
        "device_id",
        "session",
        "intensity",
        "duration_seconds",
        "temperature_c",
        "recorded_at",
    )
    list_filter = ("device_id",)
