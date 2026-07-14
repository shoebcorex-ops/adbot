import json
import logging
from datetime import datetime, timezone
from sqlalchemy import select
from app.database.session import AsyncSessionLocal
from app.database.models.models import AutomationRule, AutomationExecution, Campaign
from app.enums import CampaignStatus

logger = logging.getLogger(__name__)

class AutomationEngine:
    '''
    Event-driven automation engine.
    Applies loop mitigation and safety cooling thresholds to rule operations.
    '''
    @staticmethod
    async def trigger_event(user_id: int, event_type: str, context_data: dict) -> None:
        logger.info(f"Automation trigger event {event_type} registered for user {user_id}")
        async with AsyncSessionLocal() as session:
            stmt = select(AutomationRule).where(
                AutomationRule.user_id == user_id,
                AutomationRule.trigger_event == event_type,
                AutomationRule.is_active == True
            )
            result = await session.execute(stmt)
            rules = result.scalars().all()
            
            for rule in rules:
                # 1. Loop detection and threshold cap checks
                if rule.execution_count >= rule.max_executions:
                    rule.is_active = False
                    logger.warning(f"Automation rule {rule.id} exceeded max execution capacity. Disabling...")
                    await session.commit()
                    continue
                
                # Check cooling bounds
                now = datetime.now(timezone.utc)
                if rule.last_triggered_at:
                    elapsed = (now - rule.last_triggered_at).total_seconds()
                    if elapsed < rule.cooldown_seconds:
                        logger.info(f"Automation rule {rule.id} is currently cooling. Skipping run.")
                        continue
                
                # 2. Execute actions safely
                try:
                    actions = json.loads(rule.action_json)
                    for action in actions:
                        action_type = action.get("type")
                        if action_type == "PAUSE_CAMPAIGN":
                            camp_id = action.get("campaign_id")
                            if camp_id:
                                camp_stmt = select(Campaign).where(Campaign.id == camp_id)
                                camp_res = await session.execute(camp_stmt)
                                campaign = camp_res.scalar_one_or_none()
                                if campaign:
                                    campaign.status = CampaignStatus.PAUSED_BY_SYSTEM
                        
                    # Save audit log
                    execution = AutomationExecution(
                        rule_id=rule.id,
                        result_status="SUCCESS",
                        logs=f"Successfully triggered rule action. Context: {json.dumps(context_data)}"
                    )
                    session.add(execution)
                    rule.execution_count += 1
                    rule.last_triggered_at = now
                    await session.commit()
                except Exception as e:
                    logger.error(f"Automation execution failed: {e}")
                    execution = AutomationExecution(
                        rule_id=rule.id,
                        result_status="FAILED",
                        logs=str(e)
                    )
                    session.add(execution)
                    await session.commit()
