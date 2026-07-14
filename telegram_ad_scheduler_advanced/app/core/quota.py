import json
from sqlalchemy import select, func
from app.database.session import AsyncSessionLocal
from app.database.models.models import User, Subscription, SubscriptionPlan, UsageLedger, TelegramAccount
from app.config import settings

class QuotaManager:
    @staticmethod
    async def verify_account_limit(user_id: int) -> bool:
        async with AsyncSessionLocal() as session:
            # Query user status/subscription limits
            stmt = select(Subscription).where(Subscription.user_id == user_id)
            res = await session.execute(stmt)
            sub = res.scalar_one_or_none()
            
            max_accounts = settings.MAX_ACCOUNTS_PER_USER_FREE
            if sub and sub.status == "ACTIVE":
                max_accounts = settings.MAX_ACCOUNTS_PER_USER_PREMIUM
            
            # Count connected accounts
            count_stmt = select(func.count(TelegramAccount.id)).where(TelegramAccount.user_id == user_id)
            count_res = await session.execute(count_stmt)
            connected_count = count_res.scalar() or 0
            
            return connected_count < max_accounts

    @staticmethod
    async def increment_usage(user_id: int, metric: str, amount: int = 1) -> None:
        async with AsyncSessionLocal() as session:
            async with session.begin():
                ledger = UsageLedger(user_id=user_id, metric_name=metric, amount=amount)
                session.add(ledger)
                await session.commit()
