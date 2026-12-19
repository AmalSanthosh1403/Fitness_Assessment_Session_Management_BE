from django.contrib import admin

from apps.assessments.models import FitnessAssessment


@admin.register(FitnessAssessment)
class FitnessAssessmentAdmin(admin.ModelAdmin):
    list_display = ("id", "client", "trainer", "weight_kg", "bmi", "assessed_at")
    list_filter = ("assessed_at",)
