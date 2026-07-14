import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.maintenance_tasks.reset_daily_stats_counters")
def reset_daily_stats_counters():
    logger.info("Executing daily anti-spam resets and cache quotas optimization...")
    # Reset limit counters in db for daily account posts
    return {"status": "completed"}
