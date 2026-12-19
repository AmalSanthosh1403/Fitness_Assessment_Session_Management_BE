from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.reports.views import AssessmentReportViewSet

router = DefaultRouter()
router.register("reports", AssessmentReportViewSet, basename="report")

urlpatterns = [
    path("", include(router.urls)),
]
