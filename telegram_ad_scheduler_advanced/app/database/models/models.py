from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    String, Integer, Boolean, DateTime, ForeignKey, Text, JSON, Float,
    Column, Enum as SQLEnum, Index, CheckConstraint
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from app.enums import (
    UserStatus, AccountStatus, DestinationType, DestinationHealth,
    CampaignStatus, DeliveryStatus, ScheduleType, AdminRole, BrandingComplianceStatus
)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[UserStatus] = mapped_column(SQLEnum(UserStatus), default=UserStatus.TRIAL)
    is_terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    profile: Mapped["UserProfile"] = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preference: Mapped["UserPreference"] = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    onboarding: Mapped["OnboardingProgress"] = relationship("OnboardingProgress", back_populates="user", uselist=False, cascade="all, delete-orphan")
    accounts: Mapped[List["TelegramAccount"]] = relationship("TelegramAccount", back_populates="user", cascade="all, delete-orphan")
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="user", cascade="all, delete-orphan")
    templates: Mapped[List["MessageTemplate"]] = relationship("MessageTemplate", back_populates="user", cascade="all, delete-orphan")
    media: Mapped[List["MediaAsset"]] = relationship("MediaAsset", back_populates="user", cascade="all, delete-orphan")
    subscription: Mapped["Subscription"] = relationship("Subscription", back_populates="user", uselist=False, cascade="all, delete-orphan")
    ledger_entries: Mapped[List["UsageLedger"]] = relationship("UsageLedger", back_populates="user", cascade="all, delete-orphan")
    rules: Mapped[List["AutomationRule"]] = relationship("AutomationRule", back_populates="user", cascade="all, delete-orphan")
    message_sources: Mapped[List["MessageSource"]] = relationship("MessageSource", back_populates="user", cascade="all, delete-orphan")
    source_collections: Mapped[List["MessageSourceCollection"]] = relationship("MessageSourceCollection", back_populates="user", cascade="all, delete-orphan")
    saved_message_caches: Mapped[List["SavedMessageCache"]] = relationship("SavedMessageCache", back_populates="user", cascade="all, delete-orphan")

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(150))
    preferred_timezone: Mapped[str] = mapped_column(String(100), default="UTC")
    date_format: Mapped[str] = mapped_column(String(20), default="YYYY-MM-DD")
    time_format: Mapped[str] = mapped_column(String(10), default="24h")

    user: Mapped["User"] = relationship("User", back_populates="profile")

class UserPreference(Base):
    __tablename__ = "user_preferences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    enable_telegram_notifications: Mapped[bool] = mapped_column(Boolean, default=True)
    enable_email_notifications: Mapped[bool] = mapped_column(Boolean, default=False)
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(5)) # HH:MM
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(5))   # HH:MM

    user: Mapped["User"] = relationship("User", back_populates="preference")

class OnboardingProgress(Base):
    __tablename__ = "onboarding_progress"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    current_step: Mapped[str] = mapped_column(String(50), default="WELCOME") # WELCOME, ACCOUNT_CONNECT, DISCOVERY, CAMPAIGN_WIZARD, FINISH
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="onboarding")

class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(150))
    last_name: Mapped[Optional[str]] = mapped_column(String(150))
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    api_id: Mapped[int] = mapped_column(Integer, nullable=False)
    api_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[AccountStatus] = mapped_column(SQLEnum(AccountStatus), default=AccountStatus.PENDING)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_sent_count: Mapped[int] = mapped_column(Integer, default=0)
    flood_wait_expiry: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_error_log: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="accounts")
    encrypted_session: Mapped["EncryptedTelegramSession"] = relationship("EncryptedTelegramSession", back_populates="account", uselist=False, cascade="all, delete-orphan")
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="account")
    message_sources: Mapped[List["MessageSource"]] = relationship("MessageSource", back_populates="telegram_account", cascade="all, delete-orphan")
    saved_message_caches: Mapped[List["SavedMessageCache"]] = relationship("SavedMessageCache", back_populates="telegram_account", cascade="all, delete-orphan")

class EncryptedTelegramSession(Base):
    __tablename__ = "encrypted_telegram_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), unique=True)
    encrypted_session_data: Mapped[str] = mapped_column(Text, nullable=False) # Symmetric Fernet encryption
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    account: Mapped["TelegramAccount"] = relationship("TelegramAccount", back_populates="encrypted_session")

class TelegramAuthorizationAttempt(Base):
    __tablename__ = "telegram_authorization_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    api_id: Mapped[int] = mapped_column(Integer, nullable=False)
    api_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    phone_code_hash: Mapped[Optional[str]] = mapped_column(String(150))
    is_used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class DestinationFolder(Base):
    __tablename__ = "destination_folders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color_label: Mapped[Optional[str]] = mapped_column(String(20)) # e.g. #FF5733
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    destinations: Mapped[List["Destination"]] = relationship("Destination", back_populates="folder")

class Destination(Base):
    __tablename__ = "destinations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    folder_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("destination_folders.id", ondelete="SET NULL"))
    telegram_peer_id: Mapped[int] = mapped_column(Integer, nullable=False)
    access_hash: Mapped[Optional[int]] = mapped_column(Integer)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    destination_type: Mapped[DestinationType] = mapped_column(SQLEnum(DestinationType), nullable=False)
    forum_status: Mapped[bool] = mapped_column(Boolean, default=False)
    topic_id: Mapped[Optional[int]] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    health: Mapped[DestinationHealth] = mapped_column(SQLEnum(DestinationHealth), default=DestinationHealth.HEALTHY)
    slow_mode_seconds: Mapped[int] = mapped_column(Integer, default=0)
    
    # Custom safety barriers
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(5))
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(5))
    daily_posting_cap: Mapped[int] = mapped_column(Integer, default=10)

    # Permissions Cache
    can_send_text: Mapped[bool] = mapped_column(Boolean, default=True)
    can_send_media: Mapped[bool] = mapped_column(Boolean, default=True)
    can_embed_links: Mapped[bool] = mapped_column(Boolean, default=True)
    restriction_reason: Mapped[Optional[str]] = mapped_column(String(255))
    last_permission_check: Mapped[Optional[datetime]] = mapped_column(DateTime)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    folder: Mapped[Optional["DestinationFolder"]] = relationship("DestinationFolder", back_populates="destinations")
    campaign_destinations: Mapped[List["CampaignDestination"]] = relationship("CampaignDestination", back_populates="destination", cascade="all, delete-orphan")
    deliveries: Mapped[List["Delivery"]] = relationship("Delivery", back_populates="destination", cascade="all, delete-orphan")

class CampaignFolder(Base):
    __tablename__ = "campaign_folders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color_label: Mapped[Optional[str]] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="folder")

class MessageTemplate(Base):
    __tablename__ = "message_templates"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    tags: Mapped[Optional[str]] = mapped_column(String(255)) # Comma separated
    text_content: Mapped[Optional[str]] = mapped_column(Text)
    formatting_mode: Mapped[str] = mapped_column(String(20), default="HTML")
    button_config: Mapped[Optional[str]] = mapped_column(Text) # JSON mapping button payloads
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    user: Mapped["User"] = relationship("User", back_populates="templates")
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="template")

class MediaAsset(Base):
    __tablename__ = "media_assets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    media_type: Mapped[str] = mapped_column(String(50)) # photo, video, document, audio, gif
    local_file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    file_checksum: Mapped[str] = mapped_column(String(64), nullable=False) # SHA-256 for deduplication
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="media")
    attachments: Mapped[List["AdvertisementMedia"]] = relationship("AdvertisementMedia", back_populates="media_asset", cascade="all, delete-orphan")

class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"))
    template_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("message_templates.id", ondelete="SET NULL"))
    folder_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("campaign_folders.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    tags: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[CampaignStatus] = mapped_column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT)
    
    # Advanced Scheduler Settings
    schedule_type: Mapped[ScheduleType] = mapped_column(SQLEnum(ScheduleType), default=ScheduleType.INTERVAL)
    interval_seconds: Mapped[int] = mapped_column(Integer, default=900)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    max_runs: Mapped[Optional[int]] = mapped_column(Integer)
    total_runs_count: Mapped[int] = mapped_column(Integer, default=0)
    delay_between_destinations: Mapped[int] = mapped_column(Integer, default=10)
    randomized_delay_seconds: Mapped[int] = mapped_column(Integer, default=0) # Additional bounds
    
    # A/B message variants (JSON string containing alternative texts/media)
    ab_variants: Mapped[Optional[str]] = mapped_column(Text)

    next_run_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="campaigns")
    account: Mapped["TelegramAccount"] = relationship("TelegramAccount", back_populates="campaigns")
    template: Mapped[Optional["MessageTemplate"]] = relationship("MessageTemplate", back_populates="campaigns")
    folder: Mapped[Optional["CampaignFolder"]] = relationship("CampaignFolder", back_populates="campaigns")
    destinations: Mapped[List["CampaignDestination"]] = relationship("CampaignDestination", back_populates="campaign", cascade="all, delete-orphan")
    runs: Mapped[List["CampaignRun"]] = relationship("CampaignRun", back_populates="campaign", cascade="all, delete-orphan")
    advertisements: Mapped[List["Advertisement"]] = relationship("Advertisement", back_populates="campaign", cascade="all, delete-orphan")

class CampaignDestination(Base):
    __tablename__ = "campaign_destinations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"))
    destination_id: Mapped[int] = mapped_column(Integer, ForeignKey("destinations.id", ondelete="CASCADE"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="destinations")
    destination: Mapped["Destination"] = relationship("Destination", back_populates="campaign_destinations")

class Advertisement(Base):
    __tablename__ = "advertisements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"))
    variant_label: Mapped[str] = mapped_column(String(10), default="A") # Supports A/B splits
    text_content: Mapped[Optional[str]] = mapped_column(Text)
    formatting_mode: Mapped[str] = mapped_column(String(20), default="HTML")
    button_payload: Mapped[Optional[str]] = mapped_column(Text) # JSON string of inline keyboard links
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="advertisements")
    media_attachments: Mapped[List["AdvertisementMedia"]] = relationship("AdvertisementMedia", back_populates="advertisement", cascade="all, delete-orphan")

class AdvertisementMedia(Base):
    __tablename__ = "advertisement_media"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advertisement_id: Mapped[int] = mapped_column(Integer, ForeignKey("advertisements.id", ondelete="CASCADE"))
    media_asset_id: Mapped[int] = mapped_column(Integer, ForeignKey("media_assets.id", ondelete="CASCADE"))
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    advertisement: Mapped["Advertisement"] = relationship("Advertisement", back_populates="media_attachments")
    media_asset: Mapped["MediaAsset"] = relationship("MediaAsset", back_populates="attachments")

class CampaignRun(Base):
    __tablename__ = "campaign_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(50), default="RUNNING") # RUNNING, COMPLETED, FAILED

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="runs")
    deliveries: Mapped[List["Delivery"]] = relationship("Delivery", back_populates="campaign_run", cascade="all, delete-orphan")

class Delivery(Base):
    __tablename__ = "deliveries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_run_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaign_runs.id", ondelete="CASCADE"))
    destination_id: Mapped[int] = mapped_column(Integer, ForeignKey("destinations.id", ondelete="CASCADE"))
    status: Mapped[DeliveryStatus] = mapped_column(SQLEnum(DeliveryStatus), default=DeliveryStatus.PENDING)
    telegram_message_id: Mapped[Optional[int]] = mapped_column(Integer)
    idempotency_key: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    attempts_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    campaign_run: Mapped["CampaignRun"] = relationship("CampaignRun", back_populates="deliveries")
    destination: Mapped["Destination"] = relationship("Destination", back_populates="deliveries")

class AutomationRule(Base):
    __tablename__ = "automation_rules"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    trigger_event: Mapped[str] = mapped_column(String(100), nullable=False) # e.g. DELIVERY_FAILED, FLOOD_WAIT
    condition_json: Mapped[Optional[str]] = mapped_column(Text) # Conditions mapping
    action_json: Mapped[str] = mapped_column(Text) # Actions to run
    cooldown_seconds: Mapped[int] = mapped_column(Integer, default=300)
    max_executions: Mapped[int] = mapped_column(Integer, default=50)
    execution_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    user: Mapped["User"] = relationship("User", back_populates="rules")
    executions: Mapped[List["AutomationExecution"]] = relationship("AutomationExecution", back_populates="rule", cascade="all, delete-orphan")

class AutomationExecution(Base):
    __tablename__ = "automation_executions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule_id: Mapped[int] = mapped_column(Integer, ForeignKey("automation_rules.id", ondelete="CASCADE"))
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    result_status: Mapped[str] = mapped_column(String(50)) # SUCCESS, FAILED
    logs: Mapped[Optional[str]] = mapped_column(Text)

    rule: Mapped["AutomationRule"] = relationship("AutomationRule", back_populates="executions")

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    price_monthly: Mapped[float] = mapped_column(Float, default=0.0)
    features_quota: Mapped[str] = mapped_column(Text, nullable=False) # JSON description of limits
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    subscriptions: Mapped[List["Subscription"]] = relationship("Subscription", back_populates="plan")

class Subscription(Base):
    __tablename__ = "subscriptions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    plan_id: Mapped[int] = mapped_column(Integer, ForeignKey("subscription_plans.id"))
    status: Mapped[str] = mapped_column(String(50), default="TRIAL") # ACTIVE, TRIAL, EXPIRED, CANCELLED
    trial_start: Mapped[Optional[datetime]] = mapped_column(DateTime)
    trial_end: Mapped[Optional[datetime]] = mapped_column(DateTime)
    billing_cycle_start: Mapped[Optional[datetime]] = mapped_column(DateTime)
    billing_cycle_end: Mapped[Optional[datetime]] = mapped_column(DateTime)
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(100))

    user: Mapped["User"] = relationship("User", back_populates="subscription")
    plan: Mapped["SubscriptionPlan"] = relationship("SubscriptionPlan", back_populates="subscriptions")

class UsageLedger(Base):
    __tablename__ = "usage_ledgers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False) # MESSAGES_SENT, MEDIA_STORAGE_BYTES
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="ledger_entries")

class AdminUser(Base):
    __tablename__ = "admin_users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[AdminRole] = mapped_column(SQLEnum(AdminRole), default=AdminRole.SUPPORT_ADMIN)
    two_factor_secret: Mapped[Optional[str]] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(Integer, nullable=False) # Logs remain decoupled for safety
    admin_role: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_resource: Mapped[str] = mapped_column(String(100), nullable=False)
    before_state: Mapped[Optional[str]] = mapped_column(Text)
    after_state: Mapped[Optional[str]] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

CheckConstraint("interval_seconds >= 900", name="min_interval_check")


class MessageSource(Base):
    __tablename__ = "message_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    telegram_account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="saved_messages", nullable=False) # e.g. "saved_messages"
    source_peer_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_message_id: Mapped[int] = mapped_column(Integer, nullable=False)
    grouped_media_id: Mapped[Optional[str]] = mapped_column(String(100))
    source_mode: Mapped[str] = mapped_column(String(20), default="copy", nullable=False) # "forward" or "copy"
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cached_text_preview: Mapped[Optional[str]] = mapped_column(Text)
    cached_file_name: Mapped[Optional[str]] = mapped_column(String(255))
    cached_file_size: Mapped[Optional[int]] = mapped_column(Integer)
    cached_metadata: Mapped[Optional[dict]] = mapped_column(JSON)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="message_sources")
    telegram_account: Mapped["TelegramAccount"] = relationship("TelegramAccount", back_populates="message_sources")
    collection_items: Mapped[List["MessageSourceCollectionItem"]] = relationship("MessageSourceCollectionItem", back_populates="message_source", cascade="all, delete-orphan")


class MessageSourceCollection(Base):
    __tablename__ = "message_source_collections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    telegram_account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    source_mode: Mapped[str] = mapped_column(String(20), default="copy", nullable=False)
    sequence_mode: Mapped[str] = mapped_column(String(50), default="all_order", nullable=False)
    delay_between_messages: Mapped[int] = mapped_column(Integer, default=10)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    user: Mapped["User"] = relationship("User", back_populates="source_collections")
    items: Mapped[List["MessageSourceCollectionItem"]] = relationship("MessageSourceCollectionItem", back_populates="collection", cascade="all, delete-orphan")


class MessageSourceCollectionItem(Base):
    __tablename__ = "message_source_collection_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    collection_id: Mapped[int] = mapped_column(Integer, ForeignKey("message_source_collections.id", ondelete="CASCADE"), nullable=False)
    message_source_id: Mapped[int] = mapped_column(Integer, ForeignKey("message_sources.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    grouped_media_id: Mapped[Optional[str]] = mapped_column(String(100))
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    collection: Mapped["MessageSourceCollection"] = relationship("MessageSourceCollection", back_populates="items")
    message_source: Mapped["MessageSource"] = relationship("MessageSource", back_populates="collection_items")


class SavedMessageCache(Base):
    __tablename__ = "saved_message_caches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    telegram_account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), nullable=False)
    telegram_message_id: Mapped[int] = mapped_column(Integer, nullable=False)
    grouped_media_id: Mapped[Optional[str]] = mapped_column(String(100))
    message_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    edit_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    text_preview: Mapped[Optional[str]] = mapped_column(Text)
    file_name: Mapped[Optional[str]] = mapped_column(String(255))
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    has_media: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_links: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_forwarded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="saved_message_caches")
    telegram_account: Mapped["TelegramAccount"] = relationship("TelegramAccount", back_populates="saved_message_caches")

    __table_args__ = (
        Index("idx_saved_messages_account_msg", "telegram_account_id", "telegram_message_id", unique=True),
        Index("idx_saved_messages_date", "message_date"),
        Index("idx_saved_messages_text", "text_preview"),
    )


class BrandingConfiguration(Base):
    __tablename__ = "branding_configurations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    required_for_free_automation: Mapped[bool] = mapped_column(Boolean, default=True)
    format_template: Mapped[str] = mapped_column(String(200), default="{original_name} | {bot_username}")
    custom_bot_username: Mapped[Optional[str]] = mapped_column(String(100))
    public_brand_name: Mapped[Optional[str]] = mapped_column(String(100))
    use_actual_bot_username: Mapped[bool] = mapped_column(Boolean, default=True)
    grace_period_seconds: Mapped[int] = mapped_column(Integer, default=86400) # e.g. 24 hours
    verification_interval_seconds: Mapped[int] = mapped_column(Integer, default=43200) # e.g. 12 hours
    pause_campaigns_when_noncompliant: Mapped[bool] = mapped_column(Boolean, default=True)
    block_new_campaigns_when_noncompliant: Mapped[bool] = mapped_column(Boolean, default=True)
    policy_version: Mapped[str] = mapped_column(String(50), default="1.0")
    user_notice: Mapped[Optional[str]] = mapped_column(Text)
    created_by_admin_id: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AccountBrandingState(Base):
    __tablename__ = "account_branding_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    telegram_account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"), unique=True)
    original_first_name: Mapped[str] = mapped_column(String(150))
    original_last_name: Mapped[Optional[str]] = mapped_column(String(150))
    original_display_name: Mapped[str] = mapped_column(String(300))
    last_branded_first_name: Mapped[Optional[str]] = mapped_column(String(150))
    last_branded_last_name: Mapped[Optional[str]] = mapped_column(String(150))
    expected_display_name: Mapped[Optional[str]] = mapped_column(String(300))
    branding_configuration_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("branding_configurations.id", ondelete="SET NULL"))
    policy_version: Mapped[Optional[str]] = mapped_column(String(50))
    status: Mapped[BrandingComplianceStatus] = mapped_column(SQLEnum(BrandingComplianceStatus), default=BrandingComplianceStatus.PENDING_CONSENT)
    consented_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    manual_change_detected_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    grace_period_ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    campaigns_paused_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    restored_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    restoration_status: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class BrandingComplianceEvent(Base):
    __tablename__ = "branding_compliance_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    telegram_account_id: Mapped[int] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(100)) # e.g., "manual_removal", "restoration_success", "policy_accepted", "campaigns_paused"
    previous_status: Mapped[Optional[str]] = mapped_column(String(50))
    new_status: Mapped[str] = mapped_column(String(50))
    branding_configuration_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("branding_configurations.id", ondelete="SET NULL"))
    sanitized_details: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

