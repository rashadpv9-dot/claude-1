from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "ai_marketer",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# Periodic tasks
celery_app.conf.beat_schedule = {
    "refresh-tokens-every-30-min": {
        "task": "app.tasks.refresh_tokens.refresh_expiring_tokens",
        "schedule": crontab(minute="*/30"),
    },
    "sync-metrics-every-6-hours": {
        "task": "app.tasks.sync_metrics.sync_all_metrics",
        "schedule": crontab(hour="*/6", minute=0),
    },
    "sync-campaigns-every-hour": {
        "task": "app.tasks.sync_campaigns.sync_all_campaigns",
        "schedule": crontab(minute=0),
    },
}

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])
