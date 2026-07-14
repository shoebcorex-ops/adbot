import logging
import asyncio
from sqlalchemy import select, and_
from app.tasks.celery_app import celery_app
from app.database.session import AsyncSessionLocal
from app.database.models.models import Campaign, Destination, Delivery, EncryptedTelegramSession, TelegramAccount, Advertisement
from app.enums import DeliveryStatus, CampaignStatus
from app.telegram.client_factory import TelegramClientFactory
from app.telegram.permission_checker import TelegramPermissionChecker
from app.core.automation import AutomationEngine

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.delivery_tasks.execute_single_delivery", bind=True, max_retries=3)
def execute_single_delivery(self, campaign_id: int, destination_id: int, run_id: int, idempotency_key: str):
    return asyncio.run(_deliver_async(self, campaign_id, destination_id, run_id, idempotency_key))

async def _deliver_async(self, campaign_id: int, destination_id: int, run_id: int, idempotency_key: str):
    async with AsyncSessionLocal() as session:
        # Idempotency check to secure against double delivery
        check_stmt = select(Delivery).where(Delivery.idempotency_key == idempotency_key)
        check_res = await session.execute(check_stmt)
        if check_res.scalar_one_or_none():
            return {"status": "skipped", "reason": "Idempotency key duplicate"}

        # Register delivery placeholder
        delivery = Delivery(
            campaign_run_id=run_id,
            destination_id=destination_id,
            idempotency_key=idempotency_key,
            status=DeliveryStatus.PENDING
        )
        session.add(delivery)
        await session.flush()

        # Load campaign, account & destination
        camp_stmt = select(Campaign).where(Campaign.id == campaign_id)
        camp_res = await session.execute(camp_stmt)
        campaign = camp_res.scalar_one_or_none()

        dest_stmt = select(Destination).where(Destination.id == destination_id)
        dest_res = await session.execute(dest_stmt)
        destination = dest_res.scalar_one_or_none()

        if not campaign or not destination:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = "Missing campaign or destination"
            await session.commit()
            return {"status": "failed", "reason": "Entities not found"}

        acc_stmt = select(TelegramAccount).where(TelegramAccount.id == campaign.account_id)
        acc_res = await session.execute(acc_stmt)
        account = acc_res.scalar_one_or_none()

        sess_stmt = select(EncryptedTelegramSession).where(EncryptedTelegramSession.account_id == account.id)
        sess_res = await session.execute(sess_stmt)
        enc_session = sess_res.scalar_one_or_none()

        ad_stmt = select(Advertisement).where(Advertisement.campaign_id == campaign.id)
        ad_res = await session.execute(ad_stmt)
        advertisement = ad_res.scalar_one_or_none()

        if not account or not enc_session or not advertisement:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = "Missing accounts or advertisements"
            await session.commit()
            return {"status": "failed"}

        # Connect with Telethon Client
        factory = TelegramClientFactory()
        try:
            async with factory.get_client(
                account_id=account.id,
                api_id=account.api_id,
                api_hash=account.api_hash,
                encrypted_session=enc_session.encrypted_session_data
            ) as client:
                # Check live write permissions before posting
                perms = await TelegramPermissionChecker.check_permissions(
                    client=client,
                    peer_id=destination.telegram_peer_id,
                    topic_id=destination.topic_id
                )
                if not perms["can_send_text"]:
                    delivery.status = DeliveryStatus.SKIPPED
                    delivery.error_message = perms["restriction_reason"]
                    await session.commit()
                    
                    # Notify Automation rule engine of permission loss
                    await AutomationEngine.trigger_event(
                        user_id=campaign.user_id,
                        event_type="DELIVERY_FAILED",
                        context_data={"campaign_id": campaign.id, "reason": perms["restriction_reason"]}
                    )
                    return {"status": "skipped", "reason": perms["restriction_reason"]}

                # Respect slow-mode delays if supergroup enforces it
                if perms["slow_mode_seconds"] > 0:
                    logger.info(f"Slow mode active. Delaying delivery by {perms['slow_mode_seconds']} seconds.")
                    await asyncio.sleep(perms["slow_mode_seconds"])

                # Deliver actual advertisement message
                sent_msg = await client.send_message(
                    destination.telegram_peer_id,
                    advertisement.text_content,
                    parse_mode="html"
                )
                
                delivery.status = DeliveryStatus.DELIVERED
                delivery.telegram_message_id = sent_msg.id
                delivery.delivered_at = datetime.now(timezone.timezone.utc if hasattr(timezone, "timezone") else timezone.utc)
                await session.commit()

                # Trigger automation rules for completion
                await AutomationEngine.trigger_event(
                    user_id=campaign.user_id,
                    event_type="DELIVERY_SUCCESS",
                    context_data={"campaign_id": campaign.id, "message_id": sent_msg.id}
                )

        except Exception as e:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = str(e)
            await session.commit()
            raise self.retry(exc=e, countdown=60)

    return {"status": "completed"}
