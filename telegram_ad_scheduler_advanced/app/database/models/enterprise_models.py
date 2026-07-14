from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy import (
    String, Integer, Boolean, DateTime, ForeignKey, Text, JSON, Float,
    Column, Enum as SQLEnum, Index, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.models.models import Base, User, TelegramAccount, Campaign, SubscriptionPlan, Subscription, Payment
from app.enums import AdminRole

class AdminSession(Base):
    __tablename__ = "admin_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    token: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    user_agent: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False)

class AdminRoleModel(Base):
    __tablename__ = "admin_roles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False) # SUPER_ADMIN, OPERATIONS_ADMIN, etc.
    description: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class AdminPermission(Base):
    __tablename__ = "admin_permissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False)
    permission_group: Mapped[str] = mapped_column(String(100), nullable=False) # e.g. Users, Campaigns, System
    can_create: Mapped[bool] = mapped_column(Boolean, default=False)
    can_read: Mapped[bool] = mapped_column(Boolean, default=True)
    can_update: Mapped[bool] = mapped_column(Boolean, default=False)
    can_delete: Mapped[bool] = mapped_column(Boolean, default=False)

class AdminRoleAssignment(Base):
    __tablename__ = "admin_role_assignments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False)

class AdminLoginEvent(Base):
    __tablename__ = "admin_login_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    login_time: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    logout_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    approximate_location: Mapped[Optional[str]] = mapped_column(String(150))
    user_agent_summary: Mapped[Optional[str]] = mapped_column(String(255))
    device_label: Mapped[Optional[str]] = mapped_column(String(100))
    auth_method: Mapped[str] = mapped_column(String(50), default="password") # password, mfa
    mfa_status: Mapped[bool] = mapped_column(Boolean, default=False)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(255))
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[int] = mapped_column(Integer, nullable=False) # Admin ID or User ID
    actor_type: Mapped[str] = mapped_column(String(50), nullable=False) # ADMIN, USER, SYSTEM
    actor_role: Mapped[Optional[str]] = mapped_column(String(50))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[Optional[int]] = mapped_column(Integer)
    before_state: Mapped[Optional[str]] = mapped_column(Text) # JSON string representing state before
    after_state: Mapped[Optional[str]] = mapped_column(Text) # JSON string representing state after
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    request_id: Mapped[Optional[str]] = mapped_column(String(100))
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    user_agent_summary: Mapped[Optional[str]] = mapped_column(String(255))
    result: Mapped[str] = mapped_column(String(50), default="SUCCESS") # SUCCESS, FAILED, WARNING

class AdminNote(Base):
    __tablename__ = "admin_notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class UserRestriction(Base):
    __tablename__ = "user_restrictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    restriction_type: Mapped[str] = mapped_column(String(100), nullable=False) # BAN, SUSPENSION, WARNING, RESTRICT_CAMPAIGNS, RESTRICT_ACCOUNTS
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    banned_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime) # Null means permanent
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    appeal_status: Mapped[Optional[str]] = mapped_column(String(50)) # NONE, PENDING, ACCEPTED, REJECTED
    appeal_text: Mapped[Optional[str]] = mapped_column(Text)
    last_login_attempt: Mapped[Optional[datetime]] = mapped_column(DateTime)

class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False) # BILLING, CAMPAIGN, ACCOUNT_ISSUE, BUG, GENERAL
    priority: Mapped[str] = mapped_column(String(50), default="MEDIUM") # LOW, MEDIUM, HIGH, CRITICAL
    status: Mapped[str] = mapped_column(String(50), default="OPEN") # OPEN, PENDING_USER, PENDING_ADMIN, ESCALATED, RESOLVED, CLOSED
    assigned_admin_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    related_campaign_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="SET NULL"))
    related_payment_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("payments.id", ondelete="SET NULL"))
    related_telegram_account_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("telegram_accounts.id", ondelete="SET NULL"))
    tags: Mapped[Optional[str]] = mapped_column(String(255)) # comma-separated tags
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

class SupportMessage(Base):
    __tablename__ = "support_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False)
    sender_id: Mapped[int] = mapped_column(Integer, nullable=False) # User ID or Admin ID
    sender_type: Mapped[str] = mapped_column(String(50), nullable=False) # USER, ADMIN
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal_note: Mapped[bool] = mapped_column(Boolean, default=False)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class PlanFeature(Base):
    __tablename__ = "plan_features"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(Integer, ForeignKey("subscription_plans.id", ondelete="CASCADE"), nullable=False)
    feature_key: Mapped[str] = mapped_column(String(100), nullable=False) # max_accounts, max_campaigns, priority_queue, api_access
    feature_value: Mapped[str] = mapped_column(String(255), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

class PaymentWebhookEvent(Base):
    __tablename__ = "payment_webhook_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False) # STRIPE, RAZORPAY
    event_id: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    error_log: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    payment_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("payments.id", ondelete="SET NULL"))
    invoice_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    status: Mapped[str] = mapped_column(String(50), default="PAID") # PAID, UNPAID, VOID, REFUNDED
    pdf_url: Mapped[Optional[str]] = mapped_column(String(255))
    billing_details: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Coupon(Base):
    __tablename__ = "coupons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    discount_type: Mapped[str] = mapped_column(String(20), default="PERCENT") # PERCENT, FIXED
    discount_value: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    applicable_plans: Mapped[Optional[str]] = mapped_column(String(255)) # Comma separated slugs
    min_purchase: Mapped[float] = mapped_column(Float, default=0.0)
    max_redemptions: Mapped[Optional[int]] = mapped_column(Integer)
    per_user_limit: Mapped[int] = mapped_column(Integer, default=1)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    expiration_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    new_users_only: Mapped[bool] = mapped_column(Boolean, default=False)
    trial_eligible: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class CouponRedemption(Base):
    __tablename__ = "coupon_redemptions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    coupon_id: Mapped[int] = mapped_column(Integer, ForeignKey("coupons.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    payment_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("payments.id", ondelete="SET NULL"))
    redeemed_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Referral(Base):
    __tablename__ = "referrals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    referrer_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    referred_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    referral_code: Mapped[str] = mapped_column(String(50), nullable=False)
    registration_date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    qualification_status: Mapped[str] = mapped_column(String(50), default="PENDING") # PENDING, QUALIFIED, REJECTED
    reward_status: Mapped[str] = mapped_column(String(50), default="NONE") # NONE, REWARDED, REVERSED
    reward_type: Mapped[Optional[str]] = mapped_column(String(50)) # CASH, CREDIT, EXTENSION
    reward_amount: Mapped[float] = mapped_column(Float, default=0.0)
    fraud_status: Mapped[str] = mapped_column(String(50), default="CLEAN") # CLEAN, SUSPICIOUS, FLAG_FRAUD
    conversion_date: Mapped[Optional[datetime]] = mapped_column(DateTime)

class ReferralReward(Base):
    __tablename__ = "referral_rewards"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    referral_id: Mapped[int] = mapped_column(Integer, ForeignKey("referrals.id", ondelete="CASCADE"), nullable=False)
    reward_amount: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="PENDING") # PENDING, APPROVED, REJECTED, PAID
    approved_by_admin_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

class Broadcast(Base):
    __tablename__ = "broadcasts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    text_content: Mapped[str] = mapped_column(Text, nullable=False)
    broadcast_type: Mapped[str] = mapped_column(String(50), default="CONTROL_BOT") # CONTROL_BOT, DASHBOARD, EMAIL
    filters_json: Mapped[Optional[dict]] = mapped_column(JSON) # user filters (language, country, plan etc)
    status: Mapped[str] = mapped_column(String(50), default="DRAFT") # DRAFT, SCHEDULED, SENDING, PAUSED, CANCELLED, COMPLETED
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    total_audience_estimate: Mapped[int] = mapped_column(Integer, default=0)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    rate_limit_per_second: Mapped[int] = mapped_column(Integer, default=5)
    created_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class BroadcastAudience(Base):
    __tablename__ = "broadcast_audience"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    broadcast_id: Mapped[int] = mapped_column(Integer, ForeignKey("broadcasts.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

class BroadcastDelivery(Base):
    __tablename__ = "broadcast_deliveries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    broadcast_id: Mapped[int] = mapped_column(Integer, ForeignKey("broadcasts.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="PENDING") # PENDING, SENT, FAILED
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(String(50), default="INFO") # INFO, WARNING, EXPIRE, DISCONNECT
    channel: Mapped[str] = mapped_column(String(50), default="DASHBOARD") # DASHBOARD, TELEGRAM_BOT, EMAIL
    priority: Mapped[str] = mapped_column(String(20), default="NORMAL") # LOW, NORMAL, HIGH
    status: Mapped[str] = mapped_column(String(50), default="PENDING") # PENDING, SENT, FAILED, READ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text)

class FeatureFlag(Base):
    __tablename__ = "feature_flags"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    environment: Mapped[str] = mapped_column(String(50), default="production")
    allowed_plans: Mapped[Optional[str]] = mapped_column(String(255)) # Comma separated plan IDs/slugs
    allowed_users: Mapped[Optional[str]] = mapped_column(Text) # Comma separated user IDs
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=100) # 0 to 100
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    updated_by_admin_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class SystemSetting(Base):
    __tablename__ = "system_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(100), default="GENERAL") # BOT, SAFETY, PAYMENTS, REGISTRATION
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class BackupRecord(Base):
    __tablename__ = "backup_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    backup_type: Mapped[str] = mapped_column(String(50), default="POSTGRESQL") # POSTGRESQL, CONFIG, MEDIA_METADATA, FULL
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="STARTED") # STARTED, COMPLETED, FAILED, RETIRED
    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    storage_location: Mapped[str] = mapped_column(String(255), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False) # SHA-256
    encryption_status: Mapped[str] = mapped_column(String(50), default="ENCRYPTED")
    retention_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    restore_test_status: Mapped[str] = mapped_column(String(50), default="PENDING") # PENDING, PASSED, FAILED

class MaintenanceWindow(Base):
    __tablename__ = "maintenance_windows"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_ips: Mapped[Optional[str]] = mapped_column(Text) # comma-separated
    allow_admin_access: Mapped[bool] = mapped_column(Boolean, default=True)
    pause_campaigns: Mapped[bool] = mapped_column(Boolean, default=True)
    pause_broadcasts: Mapped[bool] = mapped_column(Boolean, default=True)
    read_only_dashboard: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class APIKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False) # Argon2 / SHA-512 secure hash
    scopes: Mapped[str] = mapped_column(String(255), nullable=False) # comma-separated scopes
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    ip_restrictions: Mapped[Optional[str]] = mapped_column(Text) # comma separated
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, default=60)
    created_by_admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class ErrorGroup(Base):
    __tablename__ = "error_groups"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, nullable=False) # hash representing stack pattern
    service: Mapped[str] = mapped_column(String(100), nullable=False) # API, BOT, TELETHON, WORKER
    severity: Mapped[str] = mapped_column(String(20), default="ERROR") # WARNING, ERROR, CRITICAL
    exception_type: Mapped[str] = mapped_column(String(150), nullable=False)
    message_pattern: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_status: Mapped[str] = mapped_column(String(50), default="UNRESOLVED") # UNRESOLVED, INVESTIGATING, RESOLVED, IGNORED
    assigned_admin_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1)

class ErrorOccurrence(Base):
    __tablename__ = "error_occurrences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(Integer, ForeignKey("error_groups.id", ondelete="CASCADE"), nullable=False)
    sanitized_stack_trace: Mapped[Text] = mapped_column(Text, nullable=False)
    full_message: Mapped[Text] = mapped_column(Text, nullable=False)
    affected_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    affected_campaign_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("campaigns.id", ondelete="SET NULL"))
    request_id: Mapped[Optional[str]] = mapped_column(String(100))
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class SystemHealthSnapshot(Base):
    __tablename__ = "system_health_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cpu_usage_pct: Mapped[float] = mapped_column(Float, nullable=False)
    memory_usage_pct: Mapped[float] = mapped_column(Float, nullable=False)
    disk_usage_pct: Mapped[float] = mapped_column(Float, nullable=False)
    load_average: Mapped[str] = mapped_column(String(50), nullable=False)
    postgres_status: Mapped[str] = mapped_column(String(50), nullable=False)
    redis_status: Mapped[str] = mapped_column(String(50), nullable=False)
    bot_status: Mapped[str] = mapped_column(String(50), nullable=False)
    celery_beat_status: Mapped[str] = mapped_column(String(50), nullable=False)
    uptime_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class QueueSnapshot(Base):
    __tablename__ = "queue_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    active_workers: Mapped[int] = mapped_column(Integer, nullable=False)
    active_task_count: Mapped[int] = mapped_column(Integer, default=0)
    reserved_task_count: Mapped[int] = mapped_column(Integer, default=0)
    scheduled_task_count: Mapped[int] = mapped_column(Integer, default=0)
    completed_task_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_task_count: Mapped[int] = mapped_column(Integer, default=0)
    queue_name: Mapped[str] = mapped_column(String(100), nullable=False)
    queue_depth: Mapped[int] = mapped_column(Integer, default=0)
    oldest_pending_task_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
