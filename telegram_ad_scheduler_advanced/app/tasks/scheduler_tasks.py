import logging
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, and_
from app.tasks.celery_app import celery_app
from app.database.session import AsyncSessionLocal
from app.database.models.models import Campaign, CampaignRun, CampaignDestination
from app.enums import CampaignStatus

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.scheduler_tasks.dispatch_due_campaigns")
def dispatch_due_campaigns() -> str:
    return asyncio.run(_async_dispatch_due_campaigns())

async def _async_dispatch_due_campaigns() -> str:
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Strict select for update skipping locked rows
            stmt = (
                select(Campaign)
                .where(and_(Campaign.status == CampaignStatus.ACTIVE, Campaign.next_run_at <= now))
                .with_for_update(skip_locked=True)
            )
            result = await session.execute(stmt)
            due_campaigns = result.scalars().all()

            if not due_campaigns:
                return "No due campaigns."

            for campaign in due_campaigns:
                run = CampaignRun(
                    campaign_id=campaign.id,
                    scheduled_at=campaign.next_run_at,
                    started_at=datetime.now(timezone.utc),
                    status="RUNNING"
                )
                session.add(run)
                await session.flush()

                # Get destinations
                dest_stmt = select(CampaignDestination).where(
                    and_(CampaignDestination.campaign_id == campaign.id, CampaignDestination.is_active == True)
                )
                dest_res = await session.execute(dest_stmt)
                cdests = dest_res.scalars().all()

                for cdest in cdests:
                    idempotency_key = f"camp_{campaign.id}_dest_{cdest.destination_id}_run_{run.id}"
                    celery_app.send_task(
                        "app.tasks.delivery_tasks.execute_single_delivery",
                        args=[campaign.id, cdest.destination_id, run.id, idempotency_key],
                        queue="delivery"
                    )

                # Increment campaign runs
                campaign.total_runs_count += 1
                campaign.last_run_at = now
                interval = max(campaign.interval_seconds, 900)
                campaign.next_run_at = now + timedelta(seconds=interval)

                if campaign.max_runs and campaign.total_runs_count >= campaign.max_runs:
                    campaign.status = CampaignStatus.COMPLETED

            await session.commit()
    return f"Processed {len(due_campaigns)} campaigns."
