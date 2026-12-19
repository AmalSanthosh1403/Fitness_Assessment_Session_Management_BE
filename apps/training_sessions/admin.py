from django.contrib import admin

from apps.training_sessions.models import FitnessSession


@admin.register(FitnessSession)
class FitnessSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "client", "trainer", "scheduled_start", "scheduled_end", "status")
    list_filter = ("status", "session_type")
