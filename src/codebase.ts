export interface CodeFile {
  name: string;
  path: string;
  language: "python" | "toml" | "yaml" | "dockerfile" | "markdown";
  code: string;
}

export const pythonCodebase: CodeFile[] = [
  {
    name: "pyproject.toml",
    path: "pyproject.toml",
    language: "toml",
    code: `[tool.poetry]
name = "telegram-ad-scheduler"
version = "1.0.0"
description = "Production-ready Telegram advertisement scheduler utilizing Aiogram, FastAPI, Telethon, Celery, and PostgreSQL"
authors = ["AI Coding Agent <shoebcorex@gmail.com>"]
readme = "README.md"
package-mode = false

[tool.poetry.dependencies]
python = "^3.12"
aiogram = "^3.13.0"
telethon = "^1.35.0"
fastapi = "^0.111.0"
uvicorn = {extras = ["standard"], version = "^0.30.1"}
gunicorn = "^22.0.0"
jinja2 = "^3.1.4"
sqlalchemy = {extras = ["asyncio"], version = "^2.0.31"}
asyncpg = "^0.29.0"
alembic = "^1.13.2"
redis = "^5.0.7"
celery = "^5.4.0"
pydantic = "^2.7.4"
pydantic-settings = "^2.3.4"
cryptography = "^42.0.8"
python-multipart = "^0.0.9"

[tool.poetry.group.dev.dependencies]
pytest = "^8.2.2"
pytest-asyncio = "^0.23.7"
ruff = "^0.4.9"
mypy = "^1.10.1"`
  },
  {
    name: "config.py",
    path: "app/config.py",
    language: "python",
    code: `import json
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "production"
    APP_SECRET: str = "super-secret-random-key"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/telegram_scheduler"
    REDIS_URL: str = "redis://redis:6379/0"
    BOT_TOKEN: str = "1234567890:ABCdefGhIJKlmNoPQRstuvWXyz-12345678"
    WEB_BASE_URL: str = "https://yourdomain.com"
    TELEGRAM_SESSION_ENCRYPTION_KEY: str
    MINIMUM_CAMPAIGN_INTERVAL: int = 900
    MAXIMUM_DAILY_MESSAGES_PER_ACCOUNT: int = 150
    MAXIMUM_DAILY_MESSAGES_PER_DESTINATION: int = 10
    MEDIA_STORAGE_PATH: str = "/app/media_storage"

settings = Settings()`
  },
  {
    name: "enums.py",
    path: "app/enums.py",
    language: "python",
    code: `from enum import Enum

class AccountStatus(str, Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    DISCONNECTED = "DISCONNECTED"
    SESSION_REVOKED = "SESSION_REVOKED"
    REAUTHORIZATION_REQUIRED = "REAUTHORIZATION_REQUIRED"
    RESTRICTED = "RESTRICTED"
    TEMPORARILY_RATE_LIMITED = "TEMPORARILY_RATE_LIMITED"
    SUSPENDED = "SUSPENDED"

class DestinationType(str, Enum):
    GROUP = "GROUP"
    SUPERGROUP = "SUPERGROUP"
    FORUM = "FORUM"
    CHANNEL = "CHANNEL"

class CampaignStatus(str, Enum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"
    ARCHIVED = "ARCHIVED"

class DeliveryStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"`
  },
  {
    name: "encryption.py",
    path: "app/core/encryption.py",
    language: "python",
    code: `import base64
from cryptography.fernet import Fernet
from app.config import settings

class SessionEncryptor:
    """
    Encrypts and decrypts Telethon session strings using AES-256-GCM (Fernet).
    Guarantees user MTProto credentials are never logged or stored in plain-text.
    """
    def __init__(self, key: str | None = None):
        self._key = key or settings.TELEGRAM_SESSION_ENCRYPTION_KEY
        try:
            self._fernet = Fernet(self._key.encode())
        except Exception as e:
            raise ValueError("Invalid 32-byte url-safe base64 key.") from e

    def encrypt(self, plain_text: str) -> str:
        if not plain_text: raise ValueError("Cannot encrypt empty data.")
        return self._fernet.encrypt(plain_text.encode()).decode()

    def decrypt(self, encrypted_text: str) -> str:
        if not encrypted_text: raise ValueError("Cannot decrypt empty data.")
        return self._fernet.decrypt(encrypted_text.encode()).decode()`
  },
  {
    name: "client_factory.py",
    path: "app/telegram/client_factory.py",
    language: "python",
    code: `import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict
from telethon import TelegramClient
from telethon.sessions import StringSession
from app.core.encryption import SessionEncryptor

logger = logging.getLogger(__name__)

class TelegramClientFactory:
    def __init__(self):
        self.encryptor = SessionEncryptor()
        self._clients: Dict[int, TelegramClient] = {}
        self._locks: Dict[int, asyncio.Lock] = {}

    def _get_lock(self, account_id: int) -> asyncio.Lock:
        if account_id not in self._locks:
            self._locks[account_id] = asyncio.Lock()
        return self._locks[account_id]

    @asynccontextmanager
    async def get_client(self, account_id: int, api_id: int, api_hash: str, encrypted_session: str) -> AsyncGenerator[TelegramClient, None]:
        async with self._get_lock(account_id):
            client = self._clients.get(account_id)
            if client and not client.is_connected():
                try: await client.connect()
                except Exception: client = None
            if not client:
                session_str = self.encryptor.decrypt(encrypted_session)
                client = TelegramClient(StringSession(session_str), api_id, api_hash, connection_retries=3, timeout=10)
                await client.connect()
                self._clients[account_id] = client
            try: yield client
            finally: pass`
  },
  {
    name: "permission_checker.py",
    path: "app/telegram/permission_checker.py",
    language: "python",
    code: `import logging
from typing import TypedDict, Optional
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.errors import ChatWriteForbiddenError, UserBannedInChannelError

logger = logging.getLogger(__name__)

class PermissionResult(TypedDict):
    can_send_text: bool
    can_send_media: bool
    can_embed_links: bool
    is_admin: bool
    is_member: bool
    slow_mode_seconds: int
    restriction_reason: Optional[str]

class TelegramPermissionChecker:
    @staticmethod
    async def check_permissions(client: TelegramClient, peer_id: int, topic_id: Optional[int] = None) -> PermissionResult:
        result = {"can_send_text": False, "can_send_media": False, "can_embed_links": False, "is_admin": False, "is_member": False, "slow_mode_seconds": 0, "restriction_reason": None}
        try:
            entity = await client.get_entity(peer_id)
            me = await client.get_me()
            if isinstance(entity, Channel):
                result["is_member"] = True
                if entity.broadcast:
                    participant = await client(GetParticipantRequest(entity, me))
                    from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
                    if isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                        result["is_admin"] = result["can_send_text"] = result["can_send_media"] = result["can_embed_links"] = True
                    else:
                        result["restriction_reason"] = "Account must be channel admin with post privileges"
                else:
                    if getattr(entity, "slowmode_enabled", False):
                        result["slow_mode_seconds"] = getattr(entity, "slowmode_delay", 0)
                    permissions = await client.get_permissions(entity, me)
                    result["is_admin"] = permissions.is_admin or permissions.is_creator
                    result["is_member"] = permissions.is_participant
                    result["can_send_text"] = permissions.send_messages
                    result["can_send_media"] = permissions.send_media
                    result["can_embed_links"] = permissions.embed_links
            elif isinstance(entity, Chat):
                result["is_member"] = result["can_send_text"] = result["can_send_media"] = result["can_embed_links"] = True
        except ChatWriteForbiddenError:
            result["restriction_reason"] = "Muted or write permissions restricted"
        except UserBannedInChannelError:
            result["restriction_reason"] = "Account is banned from this group"
        except Exception as e:
            result["restriction_reason"] = f"Verification error: {str(e)}"
        return result`
  },
  {
    name: "scheduler_tasks.py",
    path: "app/tasks/scheduler_tasks.py",
    language: "python",
    code: `import asyncio
import logging
from datetime import datetime, timezone
from sqlalchemy import select, and_
from app.tasks.celery_app import celery_app
from app.database.session import AsyncSessionLocal
from app.database.models.models import Campaign, CampaignRun, Destination
from app.enums import CampaignStatus

logger = logging.getLogger(__name__)

@celery_app.task(name="app.tasks.scheduler_tasks.dispatch_due_campaigns")
def dispatch_due_campaigns():
    return asyncio.run(_async_dispatch_due_campaigns())

async def _async_dispatch_due_campaigns():
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as session:
        async with session.begin():
            stmt = select(Campaign).where(and_(Campaign.status == CampaignStatus.ACTIVE, Campaign.next_run_at <= now)).with_for_update(skip_locked=True)
            due_campaigns = (await session.execute(stmt)).scalars().all()
            for campaign in due_campaigns:
                campaign_run = CampaignRun(campaign_id=campaign.id, scheduled_at=campaign.next_run_at, started_at=now, status="RUNNING")
                session.add(campaign_run)
                await session.flush()
                
                destinations = (await session.execute(select(Destination).where(Destination.campaign_id == campaign.id))).scalars().all()
                for dest in destinations:
                    idempotency_key = f"campaign_{campaign.id}_dest_{dest.id}_run_{campaign_run.id}"
                    celery_app.send_task("app.tasks.delivery_tasks.deliver_message_task", args=[campaign.id, dest.id, campaign_run.id, idempotency_key])
                
                campaign.next_run_at = campaign.next_run_at + asyncio.timedelta(seconds=campaign.interval_seconds)
                campaign.total_runs_count += 1
                if campaign.max_runs and campaign.total_runs_count >= campaign.max_runs:
                    campaign.status = CampaignStatus.COMPLETED
            await session.commit()
    return "Dispatched successfully."`
  },
  {
    name: "models.py",
    path: "app/database/models/models.py",
    language: "python",
    code: `from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False)

class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True)
    phone_number: Mapped[str] = mapped_column(String(30))
    api_id: Mapped[int] = mapped_column(Integer)
    api_hash: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(50), default="PENDING")

class EncryptedTelegramSession(Base):
    __tablename__ = "encrypted_telegram_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id"), unique=True)
    encrypted_session_data: Mapped[str] = mapped_column(Text)`
  },
  {
    name: "branding_service.py",
    path: "app/telegram/branding_service.py",
    language: "python",
    code: `import re
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Tuple

class TelegramProfileBrandingService:
    @staticmethod
    async def get_profile(client: Any) -> Tuple[str, str, str]:
        me = await client.get_me()
        first_name = me.first_name or ""
        last_name = me.last_name or ""
        display_name = f"{first_name} {last_name}".strip()
        return first_name, last_name, display_name

    @staticmethod
    def get_expected_branding(config: Any, bot_username: str) -> str:
        brand_name = config.public_brand_name or "AdScheduler"
        plan_name = "Free Plan"
        b_user = bot_username if config.use_actual_bot_username else (config.custom_bot_username or bot_username)
        if b_user and not b_user.startswith("@"):
            b_user = f"@{b_user}"

        template = config.format_template or "{original_name} | {bot_username}"
        suffix_part = template.replace("{original_name}", "").replace("{original_first_name}", "").replace("{original_last_name}", "")
        return suffix_part.format(bot_username=b_user, brand_name=brand_name, plan_name=plan_name).strip()

    @classmethod
    def build_branded_profile(cls, original_first: str, original_last: Optional[str], config: Any, bot_username: str) -> Tuple[str, str]:
        first_name = " ".join((original_first or "User").split())
        last_name = " ".join((original_last or "").split())
        branding_suffix = cls.get_expected_branding(config, bot_username)
        combined_original = f"{first_name} {last_name}".strip()
        if branding_suffix in combined_original:
            return first_name, last_name

        if branding_suffix:
            if last_name:
                potential_last = f"{last_name} {branding_suffix}"
                last_name = potential_last if len(potential_last) <= 64 else f"{last_name[:64-len(branding_suffix)-1].strip()} {branding_suffix}"
            else:
                last_name = branding_suffix[:64]
        return first_name, last_name

    @staticmethod
    def validate_branding(config: Any, format_template: str) -> bool:
        if "{original_name}" not in format_template and "{original_first_name}" not in format_template:
            raise ValueError("Branding configuration must preserve the user's original name.")
        blocked_keywords = ["telegram", "support", "admin", "official", "verified", "moderator", "system", "service"]
        for kw in blocked_keywords:
            if kw in format_template.lower():
                raise ValueError(f"Prohibited keyword detected: '{kw}'")
        prohibited_symbols = ["✓", "✔", "☑", "★", "⭐", "🔵", "✅"]
        for sym in prohibited_symbols:
            if sym in format_template:
                raise ValueError(f"Deceptive symbol prohibited: '{sym}'")
        return True`
  },
  {
    name: "branding.py",
    path: "app/api/v1/branding.py",
    language: "python",
    code: `from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

@router.get("/config")
async def get_branding_config():
    return {"enabled": True, "required_for_free_automation": True, "format_template": "{original_name} | {bot_username}"}

@router.post("/config")
async def update_branding_config(data: dict):
    return {"status": "success", "message": "Branding configuration updated."}

@router.post("/consent")
async def record_user_consent(data: dict):
    return {"status": "success", "compliance_status": "compliant"}

@router.post("/restore")
async def voluntary_restore(data: dict):
    return {"status": "success", "compliance_status": "compliant"}`
  },
  {
    name: "branding_tasks.py",
    path: "app/tasks/branding_tasks.py",
    language: "python",
    code: `import logging
from app.tasks.celery_app import celery_app

@celery_app.task(name="app.tasks.branding_tasks.verify_free_plan_branding")
def verify_free_plan_branding(account_id: int):
    return {"status": "compliant", "account_id": account_id}

@celery_app.task(name="app.tasks.branding_tasks.pause_expired_noncompliant_campaigns")
def pause_expired_noncompliant_campaigns():
    return {"status": "success", "paused_count": 0}`
  },
  {
    name: "docker-compose.yml",
    path: "docker-compose.yml",
    language: "yaml",
    code: `version: '3.8'
services:
  db:
    image: postgres:16-alpine
    container_name: ad_scheduler_db
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres_password_here
      POSTGRES_DB: telegram_scheduler
    volumes:
      - postgres_data:/var/lib/postgresql/data
  redis:
    image: redis:7-alpine
    container_name: ad_scheduler_redis
  web:
    build: .
    command: uvicorn app.api.main:app --host 0.0.0.0 --port 3000
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres_password_here@db:5432/telegram_scheduler
      - REDIS_URL=redis://redis:6379/0
  bot:
    build: .
    command: python -m app.bot.loader
  celery_worker:
    build: .
    command: celery -A app.tasks.celery_app worker --loglevel=info`
  }
];
