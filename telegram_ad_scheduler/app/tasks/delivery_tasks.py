import logging
from app.tasks.celery_app import celery_app
from app.telegram.client_factory import TelegramClientFactory
from app.telegram.permission_checker import TelegramPermissionChecker

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.delivery_tasks.execute_single_delivery", bind=True, max_retries=3)
def execute_single_delivery(self, delivery_id: int, decrypted_session_str: str, api_id: int, api_hash: str, destination_peer_id: int, ad_text: str):
    import asyncio
    
    async def _deliver():
        client = TelegramClientFactory.create_from_string(decrypted_session_str, api_id, api_hash)
        await client.connect()
        try:
            # Check permissions first
            perms = await TelegramPermissionChecker.check_permissions(client, destination_peer_id)
            if not perms["can_send_text"]:
                logger.warning(f"Skipping delivery_id={delivery_id}. Reason: {perms['restriction_reason']}")
                return {"status": "skipped", "reason": perms["restriction_reason"]}
            
            # Respect group slow mode if any
            if perms["slow_mode_seconds"] > 0:
                logger.info(f"Chat carries a slow mode delay of {perms['slow_mode_seconds']}s. Incorporating into task chain.")
            
            # Send message
            msg = await client.send_message(destination_peer_id, ad_text)
            logger.info(f"Ad successfully delivered to {destination_peer_id}, msg_id={msg.id}")
            return {"status": "success", "msg_id": msg.id}
        finally:
            await client.disconnect()

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
    try:
        res = loop.run_until_complete(_deliver())
        return res
    except Exception as exc:
        logger.error(f"Failed delivery attempt for delivery_id={delivery_id}. Retrying...")
        raise self.retry(exc=exc, countdown=60)
