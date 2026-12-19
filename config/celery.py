import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("fitness_assessment_be")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
