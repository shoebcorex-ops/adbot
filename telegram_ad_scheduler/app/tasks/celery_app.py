from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "telegram_ad_scheduler",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    # Configure Celery Beat to trigger the campaign dispatcher every minute
    beat_schedule={
        "dispatch-scheduled-campaigns-every-minute": {
            "task": "app.tasks.scheduler_tasks.dispatch_due_campaigns",
            "schedule": crontab(minute="*"),  # Every minute
        },
        "daily-limits-maintenance-midnight": {
            "task": "app.tasks.maintenance_tasks.reset_daily_stats_counters",
            "schedule": crontab(hour="0", minute="0"),  # Daily at midnight UTC
        },
    }
)

# Autodiscover tasks in submodules
celery_app.autodiscover_tasks([
    "app.tasks.scheduler_tasks",
    "app.tasks.delivery_tasks",
    "app.tasks.maintenance_tasks"
])
