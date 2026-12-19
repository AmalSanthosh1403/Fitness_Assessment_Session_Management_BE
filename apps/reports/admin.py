from django.contrib import admin

from apps.reports.models import AssessmentReport


@admin.register(AssessmentReport)
class AssessmentReportAdmin(admin.ModelAdmin):
    list_display = ("id", "assessment", "status", "created_at", "completed_at")
    list_filter = ("status",)
