from enum import Enum

class UserStatus(str, Enum):
    ACTIVE = "ACTIVE"
    TRIAL = "TRIAL"
    LIMITED = "LIMITED"
    SUSPENDED = "SUSPENDED"
    BANNED = "BANNED"
    DELETED = "DELETED"

class AccountStatus(str, Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    FLOOD_WAIT = "FLOOD_WAIT"
    RESTRICTED = "RESTRICTED"
    REAUTH_REQUIRED = "REAUTH_REQUIRED"
    DISCONNECTED = "DISCONNECTED"

class DestinationType(str, Enum):
    GROUP = "GROUP"
    SUPERGROUP = "SUPERGROUP"
    CHANNEL = "CHANNEL"
    FORUM_TOPIC = "FORUM_TOPIC"

class DestinationHealth(str, Enum):
    HEALTHY = "HEALTHY"
    WARNING = "WARNING"
    SLOW_MODE = "SLOW_MODE"
    FORBIDDEN = "FORBIDDEN"
    TOPIC_CLOSED = "TOPIC_CLOSED"
    UNAVAILABLE = "UNAVAILABLE"

class CampaignStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_VALIDATION = "PENDING_VALIDATION"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    SCHEDULED = "SCHEDULED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    PAUSED_BY_SYSTEM = "PAUSED_BY_SYSTEM"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"
    ARCHIVED = "ARCHIVED"

class DeliveryStatus(str, Enum):
    PENDING = "PENDING"
    DELIVERED = "DELIVERED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"
    RETRYING = "RETRYING"

class ScheduleType(str, Enum):
    ONCE = "ONCE"
    INTERVAL = "INTERVAL"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    CUSTOM = "CUSTOM"

class AdminRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    OPERATIONS_ADMIN = "OPERATIONS_ADMIN"
    SUPPORT_ADMIN = "SUPPORT_ADMIN"
    COMPLIANCE_MODERATOR = "COMPLIANCE_MODERATOR"
    BILLING_ADMIN = "BILLING_ADMIN"
    AUDITOR = "AUDITOR"

class BrandingComplianceStatus(str, Enum):
    NOT_REQUIRED = "not_required"
    PENDING_CONSENT = "pending_consent"
    COMPLIANT = "compliant"
    VERIFICATION_DUE = "verification_due"
    MANUALLY_MODIFIED = "manually_modified"
    GRACE_PERIOD = "grace_period"
    CAMPAIGNS_PAUSED = "campaigns_paused"
    PREMIUM_EXEMPT = "premium_exempt"
    ACCOUNT_DISCONNECTED = "account_disconnected"
    RESTORATION_FAILED = "restoration_failed"

