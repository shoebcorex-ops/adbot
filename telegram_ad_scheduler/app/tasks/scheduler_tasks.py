import logging
from datetime import datetime, timezone
from sqlalchemy import select, and_
from app.tasks.celery_app import celery_app
from app.database.session import AsyncSessionLocal
from app.database.models.models import Campaign, CampaignRun, Destination
from app.enums import CampaignStatus, DeliveryStatus

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.scheduler_tasks.dispatch_due_campaigns")
def dispatch_due_campaigns() -> str:
    """
    Periodic dispatcher task triggered by Celery Beat.
    Identifies due campaigns, locks rows with SELECT FOR UPDATE SKIP LOCKED,
    calculates next runtime schedules, and spawns parallel sub-tasks per destination safely.
    """
    # Runs async logic inside standard Celery task context
    import asyncio
    return asyncio.run(_async_dispatch_due_campaigns())


async def _async_dispatch_due_campaigns() -> str:
    now = datetime.now(timezone.utc)
    logger.info(f"Starting dispatcher check at {now.isoformat()}")

    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Use SELECT FOR UPDATE SKIP LOCKED on campaigns due for sending
            stmt = (
                select(Campaign)
                .where(
                    and_(
                        Campaign.status == CampaignStatus.ACTIVE,
                        Campaign.next_run_at <= now
                    )
                )
                .with_for_update(skip_locked=True)
            )
            result = await session.execute(stmt)
            due_campaigns = result.scalars().all()

            if not due_campaigns:
                return "No campaign runs are due at this moment."

            logger.info(f"Found {len(due_campaigns)} campaigns ready to run.")

            for campaign in due_campaigns:
                # 1. Register a CampaignRun entry for auditing and locks
                campaign_run = CampaignRun(
                    campaign_id=campaign.id,
                    scheduled_at=campaign.next_run_at,
                    started_at=datetime.now(timezone.utc),
                    status="RUNNING"
                )
                session.add(campaign_run)
                await session.flush()  # Gen ID

                # 2. Get active destinations for this campaign
                # For each destination, dispatch an independent celery delivery task
                dest_stmt = select(Destination).where(
                    and_(
                        Destination.campaign_id == campaign.id,
                        Destination.is_active == True
                    )
                )
                dest_res = await session.execute(dest_stmt)
                destinations = dest_res.scalars().all()

                logger.info(f"Dispatching campaign '{campaign.name}' to {len(destinations)} active destinations.")

                for dest in destinations:
                    # Idempotency key constructed from Run, Campaign, and Destination
                    idempotency_key = f"campaign_{campaign.id}_dest_{dest.id}_run_{campaign_run.id}"
                    
                    # Dispatch Celery delivery sub-task
                    celery_app.send_task(
                        "app.tasks.delivery_tasks.deliver_message_task",
                        args=[campaign.id, dest.id, campaign_run.id, idempotency_key],
                        queue="delivery"
                    )

                # 3. Calculate next run schedule using campaign interval
                # Default minimum interval limit enforced (e.g., 15 minutes)
                interval_seconds = max(campaign.interval_seconds, 900)
                campaign.next_run_at = campaign.next_run_at + asyncio.timedelta(seconds=interval_seconds)
                campaign.last_run_at = now
                campaign.total_runs_count += 1

                # If campaign hit its maximum executions cap, transition to COMPLETED
                if campaign.max_runs and campaign.total_runs_count >= campaign.max_runs:
                    campaign.status = CampaignStatus.COMPLETED
                    logger.info(f"Campaign {campaign.id} completed its maximum limit of {campaign.max_runs} runs.")

            await session.commit()

    return f"Successfully processed {len(due_campaigns)} scheduled campaigns."
