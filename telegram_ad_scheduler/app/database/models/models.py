from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    String, Integer, Boolean, DateTime, ForeignKey, Text, JSON,
    Column, Enum as SQLEnum, Index, CheckConstraint
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from app.enums import AccountStatus, DestinationType, CampaignStatus, DeliveryStatus, ScheduleType


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    accounts: Mapped[List["TelegramAccount"]] = relationship("TelegramAccount", back_populates="user", cascade="all, delete-orphan")
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="user", cascade="all, delete-orphan")
    preferences: Mapped["UserPreference"] = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    timezone: Mapped[str] = mapped_column(String(100), default="UTC")
    language: Mapped[str] = mapped_column(String(10), default="en")
    enable_notifications: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped["User"] = relationship("User", back_populates="preferences")


class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(150))
    last_name: Mapped[Optional[str]] = mapped_column(String(150))
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)  # Masked in UI
    api_id: Mapped[int] = mapped_column(Integer, nullable=False)
    api_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[AccountStatus] = mapped_column(SQLEnum(AccountStatus), default=AccountStatus.PENDING)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_sent_count: Mapped[int] = mapped_column(Integer, default=0)
    last_validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="accounts")
    encrypted_session: Mapped["EncryptedTelegramSession"] = relationship("EncryptedTelegramSession", back_populates="account", uselist=False, cascade="all, delete-orphan")


class EncryptedTelegramSession(Base):
    __tablename__ = "encrypted_telegram_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), unique=True)
    encrypted_session_data: Mapped[str] = mapped_column(Text, nullable=False)  # Encrypted StringSession (AES)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    account: Mapped["TelegramAccount"] = relationship("TelegramAccount", back_populates="encrypted_session")


class TelegramAuthorizationAttempt(Base):
    __tablename__ = "telegram_authorization_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    auth_token: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)  # Single-use short-lived
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    api_id: Mapped[int] = mapped_column(Integer, nullable=False)
    api_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    phone_code_hash: Mapped[Optional[str]] = mapped_column(String(150))  # Telethon internal verification hash
    is_used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class Destination(Base):
    __tablename__ = "destinations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"))
    telegram_peer_id: Mapped[int] = mapped_column(Integer, nullable=False)
    access_hash: Mapped[Optional[int]] = mapped_column(Integer)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    destination_type: Mapped[DestinationType] = mapped_column(SQLEnum(DestinationType), nullable=False)
    forum_status: Mapped[bool] = mapped_column(Boolean, default=False)
    topic_id: Mapped[Optional[int]] = mapped_column(Integer)  # Forum specific topic
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Scheduling boundaries
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(5))  # HH:MM
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(5))    # HH:MM
    daily_campaign_limit: Mapped[int] = mapped_column(Integer, default=10)
    minimum_interval: Mapped[int] = mapped_column(Integer, default=900)  # Seconds (900s = 15m)

    # Permission cached state
    last_permission_check: Mapped[Optional[datetime]] = mapped_column(DateTime)
    can_send_text: Mapped[bool] = mapped_column(Boolean, default=True)
    can_send_media: Mapped[bool] = mapped_column(Boolean, default=True)
    can_embed_links: Mapped[bool] = mapped_column(Boolean, default=True)
    slow_mode_seconds: Mapped[int] = mapped_column(Integer, default=0)
    restriction_reason: Mapped[Optional[str]] = mapped_column(String(255))

    # Audit history
    last_successful_post: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_failure: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="destinations")
    deliveries: Mapped[List["Delivery"]] = relationship("Delivery", back_populates="destination", cascade="all, delete-orphan")


class Advertisement(Base):
    __tablename__ = "advertisements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    text_content: Mapped[Optional[str]] = mapped_column(Text)
    formatting_mode: Mapped[str] = mapped_column(String(20), default="HTML")  # HTML, Markdown, Plain
    is_forward_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    is_copy_mode: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Source variables for Copy/Forward Mode
    source_peer_id: Mapped[Optional[int]] = mapped_column(Integer)
    source_message_id: Mapped[Optional[int]] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    media_items: Mapped[List["AdvertisementMedia"]] = relationship("AdvertisementMedia", back_populates="advertisement", cascade="all, delete-orphan")
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="advertisement")


class AdvertisementMedia(Base):
    __tablename__ = "advertisement_media"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    advertisement_id: Mapped[int] = mapped_column(Integer, ForeignKey("advertisements.id", ondelete="CASCADE"))
    media_type: Mapped[str] = mapped_column(String(50))  # photo, video, document, audio
    bot_file_id: Mapped[Optional[str]] = mapped_column(String(255))  # TG Bot API file id
    local_file_path: Mapped[Optional[str]] = mapped_column(String(255))  # Downloaded privately
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    advertisement: Mapped["Advertisement"] = relationship("Advertisement", back_populates="media_items")


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    advertisement_id: Mapped[int] = mapped_column(Integer, ForeignKey("advertisements.id"))
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[CampaignStatus] = mapped_column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT)
    
    # Scheduler options
    schedule_type: Mapped[ScheduleType] = mapped_column(SQLEnum(ScheduleType), default=ScheduleType.INTERVAL)
    interval_seconds: Mapped[int] = mapped_column(Integer, default=900)  # CheckConstraint minimum 900
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    max_runs: Mapped[Optional[int]] = mapped_column(Integer)
    total_runs_count: Mapped[int] = mapped_column(Integer, default=0)
    delay_between_destinations: Mapped[int] = mapped_column(Integer, default=10) # Avoid trigger telegram spam alarms

    next_run_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="campaigns")
    advertisement: Mapped["Advertisement"] = relationship("Advertisement", back_populates="campaigns")
    destinations: Mapped[List["Destination"]] = relationship("Destination", back_populates="campaigns", cascade="all, delete-orphan")
    runs: Mapped[List["CampaignRun"]] = relationship("CampaignRun", back_populates="campaign", cascade="all, delete-orphan")


class CampaignRun(Base):
    __tablename__ = "campaign_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(50), default="RUNNING")  # RUNNING, COMPLETED, FAILED

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="runs")
    deliveries: Mapped[List["Delivery"]] = relationship("Delivery", back_populates="campaign_run", cascade="all, delete-orphan")


class Delivery(Base):
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_run_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaign_runs.id", ondelete="CASCADE"))
    destination_id: Mapped[int] = mapped_column(Integer, ForeignKey("destinations.id", ondelete="CASCADE"))
    status: Mapped[DeliveryStatus] = mapped_column(SQLEnum(DeliveryStatus), default=DeliveryStatus.PENDING)
    telegram_message_id: Mapped[Optional[int]] = mapped_column(Integer)
    idempotency_key: Mapped[str] = mapped_column(String(150), unique=True, nullable=False) # Guard
    attempts_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    campaign_run: Mapped["CampaignRun"] = relationship("CampaignRun", back_populates="deliveries")
    destination: Mapped["Destination"] = relationship("Destination", back_populates="deliveries")


# Ensure database checks are set at DB layer for compliance
CheckConstraint("interval_seconds >= 900", name="min_interval_check")
