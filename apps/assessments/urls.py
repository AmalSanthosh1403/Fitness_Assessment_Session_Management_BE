from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.assessments.views import FitnessAssessmentViewSet

router = DefaultRouter()
router.register("assessments", FitnessAssessmentViewSet, basename="assessment")

urlpatterns = [
    path("", include(router.urls)),
]
