import redis as redis_lib
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


def health_check(_request) -> JsonResponse:
    """Verify PostgreSQL and Redis connectivity."""
    db_ok = False
    redis_ok = False

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
        db_ok = True
    except Exception:
        db_ok = False

    try:
        client = redis_lib.from_url(settings.CELERY_BROKER_URL, socket_connect_timeout=2)
        redis_ok = bool(client.ping())
    except Exception:
        redis_ok = False

    status_code = 200 if (db_ok and redis_ok) else 503
    return JsonResponse(
        {
            "status": "ok" if status_code == 200 else "degraded",
            "database": "up" if db_ok else "down",
            "redis": "up" if redis_ok else "down",
        },
        status=status_code,
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health-check"),
    # OpenAPI / Swagger Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API v1 endpoints
    path("api/v1/", include("apps.users.urls")),
    path("api/v1/", include("apps.training_sessions.urls")),
    path("api/v1/", include("apps.assessments.urls")),
    path("api/v1/", include("apps.reports.urls")),
    path("api/v1/", include("apps.devices.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
