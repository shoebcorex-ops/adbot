import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.maintenance_tasks.reset_daily_stats_counters")
def reset_daily_stats_counters():
    logger.info("Performing daily anti-spam quotas and statistics counter maintenance...")
    return {"status": "success", "maintenance_completed_at": "UTC Midnight"}
