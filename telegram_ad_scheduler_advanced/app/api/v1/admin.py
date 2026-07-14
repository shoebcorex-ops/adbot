import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr, Field
from passlib.context import CryptContext

logger = logging.getLogger(__name__)
router = APIRouter()
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Request / Response Schemas
class AdminLoginSchema(BaseModel):
    username: str
    password: str

class AdminUserCreateSchema(BaseModel):
    username: str
    email: str
    password: str
    role: str

class UserBanSchema(BaseModel):
    reason: str
    duration_days: Optional[int] = None
    restriction_type: str = "BAN"

class CouponCreateSchema(BaseModel):
    code: str
    description: Optional[str] = None
    discount_type: str
    discount_value: float
    applicable_plans: Optional[str] = None
    max_redemptions: Optional[int] = None

class BroadcastCreateSchema(BaseModel):
    title: str
    text_content: str
    broadcast_type: str = "CONTROL_BOT"
    filters: Optional[Dict[str, Any]] = None

class FeatureFlagSchema(BaseModel):
    key: str
    name: str
    description: Optional[str] = None
    is_enabled: bool
    allowed_plans: Optional[str] = None

# Mock authentication state helper
async def get_current_admin(token: str = Query("admin_bearer_jwt_auth_token")):
    if token != "admin_bearer_jwt_auth_token":
        raise HTTPException(status_code=401, detail="Invalid admin session token.")
    return {"id": 1, "username": "superuser", "role": "SUPER_ADMIN"}

@router.post("/login")
async def admin_login(data: AdminLoginSchema):
    if data.username == "superuser" and data.password == "supersecurepass":
        return {
            "token": "admin_bearer_jwt_auth_token",
            "role": "SUPER_ADMIN",
            "mfa_required": True,
            "session_expires_in": 3600
        }
    raise HTTPException(status_code=401, detail="Unauthorized admin login attempt.")

# --- 13.1 Dashboard ---
@router.get("/dashboard")
async def get_dashboard_data(admin=Depends(get_current_admin)):
    return {
        "summary": {
            "total_users": 1284,
            "active_users_today": 482,
            "new_users_today": 32,
            "new_users_this_month": 415,
            "banned_users": 18,
            "free_users": 742,
            "trial_users": 312,
            "premium_users": 230,
            "expired_subscriptions": 45,
            "connected_telegram_accounts": 512,
            "active_telegram_accounts": 485,
            "reauthorization_required_accounts": 27,
            "total_campaigns": 3842,
            "active_campaigns": 612,
            "scheduled_campaigns": 142,
            "failed_campaigns": 54,
            "paused_campaigns": 98,
            "total_target_groups": 1520,
            "healthy_groups": 1450,
            "unhealthy_groups": 70,
            "deliveries_today": 48291,
            "successful_deliveries_today": 47910,
            "failed_deliveries_today": 381,
            "revenue_today": 1280.00,
            "revenue_this_month": 34812.00,
            "pending_payments": 8,
            "open_support_tickets": 14,
            "critical_system_errors": 0,
            "active_celery_workers": 4,
            "queue_depth": 12,
            "redis_status": "ONLINE",
            "postgresql_status": "ONLINE",
            "scheduler_status": "ONLINE",
            "disk_usage_pct": 42.5,
            "memory_usage_pct": 68.2,
            "cpu_usage_pct": 14.7
        },
        "charts": {
            "user_registrations": [
                {"date": "2026-07-08", "registrations": 22},
                {"date": "2026-07-09", "registrations": 31},
                {"date": "2026-07-10", "registrations": 28},
                {"date": "2026-07-11", "registrations": 35},
                {"date": "2026-07-12", "registrations": 45},
                {"date": "2026-07-13", "registrations": 39},
                {"date": "2026-07-14", "registrations": 32}
            ],
            "revenue_trend": [
                {"date": "2026-07-08", "amount": 950},
                {"date": "2026-07-09", "amount": 1100},
                {"date": "2026-07-10", "amount": 1050},
                {"date": "2026-07-11", "amount": 1400},
                {"date": "2026-07-12", "amount": 1650},
                {"date": "2026-07-13", "amount": 1500},
                {"date": "2026-07-14", "amount": 1280}
            ]
        }
    }

# --- 13.2 Users Module ---
@router.get("/users")
async def list_users(
    page: int = 1,
    limit: int = 20,
    search: Optional[str] = None,
    status: Optional[str] = None,
    admin=Depends(get_current_admin)
):
    return {
        "users": [
            {
                "id": 1,
                "telegram_id": 98217362,
                "username": "corex_dev",
                "display_name": "Shoeb Corex",
                "email": "shoebcorex@gmail.com",
                "country": "US",
                "language": "en",
                "timezone": "America/New_York",
                "plan": "PREMIUM",
                "subscription_status": "ACTIVE",
                "connected_accounts": 3,
                "active_campaigns": 2,
                "target_groups": 15,
                "total_deliveries": 14201,
                "status": "ACTIVE",
                "risk_status": "LOW",
                "registered_at": "2026-01-10T12:00:00Z",
                "last_active_at": "2026-07-14T09:30:00Z"
            }
        ],
        "total_count": 1,
        "page": page,
        "total_pages": 1
    }

@router.get("/users/{id}")
async def get_user_detail(id: int, admin=Depends(get_current_admin)):
    return {
        "id": id,
        "telegram_id": 98217362,
        "username": "corex_dev",
        "display_name": "Shoeb Corex",
        "email": "shoebcorex@gmail.com",
        "country": "US",
        "language": "en",
        "timezone": "America/New_York",
        "plan": "PREMIUM",
        "subscription_status": "ACTIVE",
        "status": "ACTIVE",
        "accounts": [
            {"id": 12, "label": "Main Business Bot", "phone": "+1******4321", "status": "ACTIVE"}
        ],
        "campaigns": [
            {"id": 101, "name": "Summer Promo AD", "status": "ACTIVE", "success_count": 4821}
        ],
        "audit_logs": [
            {"id": 501, "action": "LOGIN", "timestamp": "2026-07-14T09:30:00Z", "ip": "108.***.***.1"}
        ]
    }

@router.post("/users/{id}/ban")
async def ban_user(id: int, data: UserBanSchema, admin=Depends(get_current_admin)):
    return {
        "status": "success",
        "message": f"User {id} restricted successfully with type {data.restriction_type}.",
        "audit": {
            "action": "USER_RESTRICT",
            "actor": admin["username"],
            "reason": data.reason,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    }

@router.post("/users/{id}/unban")
async def unban_user(id: int, reason: str = Query(...), admin=Depends(get_current_admin)):
    return {
        "status": "success",
        "message": f"Restrictions lifted for user {id}.",
        "reason": reason
    }

@router.get("/subscriptions")
async def get_subscriptions(page: int = 1, limit: int = 20, admin=Depends(get_current_admin)):
    return {
        "subscriptions": [
            {
                "id": 1,
                "user_id": 1,
                "username": "corex_dev",
                "plan_name": "PREMIUM",
                "status": "ACTIVE",
                "billing_provider": "Stripe",
                "subscription_id": "sub_1H23jKIH8Fsd7G2",
                "trial_end": "2026-02-10T12:00:00Z",
                "renewal_date": "2026-08-10T12:00:00Z"
            }
        ],
        "total": 1
    }

@router.get("/telegram-accounts")
async def get_telegram_accounts(admin=Depends(get_current_admin)):
    return {
        "accounts": [
            {
                "id": 12,
                "user_id": 1,
                "label": "Marketing Bot A",
                "phone_masked": "+1******4321",
                "tg_username": "marketing_a_bot",
                "tg_id": 12849204,
                "session_health": "HEALTHY",
                "connection_status": "CONNECTED",
                "is_reauth_required": False
            }
        ]
    }

@router.get("/support-tickets")
async def get_support_tickets(status: Optional[str] = None, admin=Depends(get_current_admin)):
    return {
        "tickets": [
            {
                "ticket_number": "TKT-8902",
                "user_id": 1,
                "username": "corex_dev",
                "subject": "Unable to connect Telethon session on second account",
                "category": "ACCOUNT_ISSUE",
                "priority": "HIGH",
                "status": "OPEN",
                "assigned_admin": "superuser",
                "created_at": "2026-07-13T14:32:00Z"
            }
        ]
    }

# --- 13.3 Campaigns Module ---
@router.get("/campaigns")
async def get_campaigns(status: Optional[str] = None, admin=Depends(get_current_admin)):
    return {
        "campaigns": [
            {
                "id": 101,
                "name": "Summer Promo AD",
                "username": "corex_dev",
                "status": "ACTIVE",
                "destinations_count": 15,
                "success_count": 4821,
                "fail_count": 12,
                "next_run_at": "2026-07-14T12:00:00Z"
            }
        ]
    }

@router.get("/campaigns/{id}")
async def get_campaign_detail(id: int, admin=Depends(get_current_admin)):
    return {
        "id": id,
        "name": "Summer Promo AD",
        "status": "ACTIVE",
        "description": "Enterprise campaign scheduled weekly",
        "ab_variants_active": True,
        "destinations": [
            {"id": 15, "title": "Crypto Marketing Group", "type": "SUPERGROUP", "health": "HEALTHY"}
        ]
    }

@router.get("/message-sources")
async def get_message_sources(admin=Depends(get_current_admin)):
    return {
        "sources": [
            {
                "id": 1,
                "user_id": 1,
                "type": "saved_messages",
                "content_type": "PHOTO_AND_TEXT",
                "is_available": True,
                "last_verified": "2026-07-14T08:00:00Z"
            }
        ]
    }

@router.get("/target-groups")
async def get_target_groups(admin=Depends(get_current_admin)):
    return {
        "groups": [
            {
                "id": 15,
                "title": "Crypto Marketing Group",
                "telegram_id": -10019284204,
                "type": "SUPERGROUP",
                "username": "cryptomarketing",
                "slow_mode_seconds": 10,
                "health": "HEALTHY"
            }
        ]
    }

# --- 13.4 Monetization ---
@router.get("/plans")
async def get_plans(admin=Depends(get_current_admin)):
    return [
        {"name": "Free Plan", "slug": "free", "price": 0.0, "is_active": True},
        {"name": "Standard Plan", "slug": "standard", "price": 29.0, "is_active": True},
        {"name": "Enterprise Plan", "slug": "enterprise", "price": 199.0, "is_active": True}
    ]

@router.get("/payments")
async def get_payments(admin=Depends(get_current_admin)):
    return [
        {
            "id": 9812,
            "username": "corex_dev",
            "provider": "Stripe",
            "amount": 199.00,
            "status": "COMPLETED",
            "date": "2026-07-14T01:10:00Z"
        }
    ]

@router.post("/coupons")
async def create_coupon(data: CouponCreateSchema, admin=Depends(get_current_admin)):
    return {"status": "success", "code": data.code, "message": "Coupon generated."}

@router.get("/coupons")
async def get_coupons(admin=Depends(get_current_admin)):
    return [{"code": "SUMMER50", "discount_value": 50.0, "discount_type": "PERCENT", "is_active": True}]

@router.get("/referrals")
async def get_referrals(admin=Depends(get_current_admin)):
    return [{"referrer": "corex_dev", "referred": "sub_user", "status": "QUALIFIED", "reward_paid": True}]

@router.get("/revenue-reports")
async def get_revenue_reports(admin=Depends(get_current_admin)):
    return {
        "gross_revenue": 34812.00,
        "net_revenue": 32800.00,
        "refunds": 412.00,
        "mrr": 31200.00,
        "churn_rate_pct": 2.1
    }

# --- 13.5 Communication ---
@router.post("/broadcasts")
async def create_broadcast(data: BroadcastCreateSchema, admin=Depends(get_current_admin)):
    return {"status": "success", "message": "Broadcast enqueued for delivery to workers."}

@router.get("/broadcasts")
async def list_broadcasts(admin=Depends(get_current_admin)):
    return [{"title": "System Upgrade Notice", "status": "COMPLETED", "sent": 1284, "failed": 0}]

@router.get("/notifications")
async def get_notifications(admin=Depends(get_current_admin)):
    return [{"id": 1, "username": "corex_dev", "title": "Account verification due", "status": "SENT"}]

@router.get("/message-templates")
async def get_message_templates(admin=Depends(get_current_admin)):
    return [{"name": "Welcome template", "language": "en", "status": "ACTIVE"}]

# --- 13.6 System & Health ---
@router.get("/workers")
async def get_celery_workers(admin=Depends(get_current_admin)):
    return {
        "workers": [
            {"hostname": "worker-1.local", "status": "ONLINE", "active_tasks": 2, "completed": 1042},
            {"hostname": "worker-2.local", "status": "ONLINE", "active_tasks": 0, "completed": 954}
        ]
    }

@router.get("/queues")
async def get_queues(admin=Depends(get_current_admin)):
    return {
        "queues": [
            {"name": "campaign_dispatch", "depth": 0, "priority": "HIGH"},
            {"name": "branding_check", "depth": 12, "priority": "LOW"}
        ]
    }

@router.get("/server-health")
async def get_server_health(admin=Depends(get_current_admin)):
    return {
        "api": "OK",
        "bot": "OK",
        "postgres": "OK",
        "redis": "OK",
        "celery_beat": "OK",
        "cpu_percent": 14.7,
        "memory_percent": 68.2,
        "disk_percent": 42.5
    }

@router.get("/feature-flags")
async def get_feature_flags(admin=Depends(get_current_admin)):
    return [{"key": "enable_ab_testing", "name": "Enable A/B Campaigns", "is_enabled": True}]

@router.get("/bot-settings")
async def get_bot_settings(admin=Depends(get_current_admin)):
    return {"bot_name": "Ad Scheduler Bot", "welcome_message": "Hello! I scheduler ads."}

@router.get("/branding")
async def get_branding_compliance(admin=Depends(get_current_admin)):
    return {"branding_enabled": True, "compliant_accounts": 485, "noncompliant_accounts": 27}

@router.get("/backups")
async def get_backups(admin=Depends(get_current_admin)):
    return [{"backup_id": 1042, "size_mb": 420.5, "status": "COMPLETED", "date": "2026-07-13T23:00:00Z"}]

@router.post("/backups")
async def trigger_backup(admin=Depends(get_current_admin)):
    return {"status": "success", "message": "Background backup initialized.", "backup_id": 1043}

@router.get("/maintenance")
async def get_maintenance(admin=Depends(get_current_admin)):
    return {"maintenance_mode": False, "scheduled_window": None}

# --- 13.7 Security ---
@router.get("/admin-accounts")
async def get_admin_accounts(admin=Depends(get_current_admin)):
    return [{"username": "superuser", "role": "SUPER_ADMIN", "mfa_enabled": True}]

@router.get("/roles")
async def get_roles(admin=Depends(get_current_admin)):
    return [{"name": "SUPER_ADMIN", "permissions": "ALL"}]

@router.get("/permissions")
async def get_permissions(admin=Depends(get_current_admin)):
    return {"Users": ["READ", "WRITE"], "System": ["ALL"]}

@router.get("/login-history")
async def get_login_history(admin=Depends(get_current_admin)):
    return [{"admin": "superuser", "ip_hash": "23a1ef...8a", "status": "SUCCESS", "date": "2026-07-14T02:00:00Z"}]

@router.get("/audit-logs")
async def get_audit_logs(admin=Depends(get_current_admin)):
    return [
        {
            "actor": "superuser",
            "action": "CONFIG_UPDATE",
            "resource": "Branding",
            "reason": "Updated default separation suffix",
            "date": "2026-07-14T01:30:00Z"
        }
    ]

@router.get("/api-keys")
async def get_api_keys(admin=Depends(get_current_admin)):
    return [{"name": "Main Integration Key", "scopes": "READ,WRITE", "active": True}]

# --- 13.8 Reports ---
@router.get("/reports/users")
async def get_user_reports(admin=Depends(get_current_admin)):
    return {"total_registrations": 1284, "conversion_rate_pct": 17.9}

@router.get("/reports/campaigns")
async def get_campaign_reports(admin=Depends(get_current_admin)):
    return {"average_campaigns_per_user": 3.0, "completion_rate_pct": 94.2}

@router.get("/reports/deliveries")
async def get_delivery_reports(admin=Depends(get_current_admin)):
    return {"total_deliveries": 1048210, "success_rate_pct": 98.4}

@router.get("/reports/financial")
async def get_financial_reports(admin=Depends(get_current_admin)):
    return {"net_revenue": 32800.00, "recurring_revenue": 31200.00}

# --- 13.9 Logs ---
@router.get("/logs/campaigns")
async def get_campaign_logs(admin=Depends(get_current_admin)):
    return [{"event": "CAMPAIGN_DISPATCH_SUCCESS", "campaign_id": 101, "date": "2026-07-14T02:15:00Z"}]

@router.get("/logs/telegram")
async def get_telegram_logs(admin=Depends(get_current_admin)):
    return [{"event": "TELEGRAM_RPC_OK", "account_id": 12, "date": "2026-07-14T02:15:00Z"}]

@router.get("/logs/payments")
async def get_payment_logs(admin=Depends(get_current_admin)):
    return [{"event": "STRIPE_WEBHOOK_RECEIVED", "type": "invoice.payment_succeeded"}]

@router.get("/errors")
async def get_errors(admin=Depends(get_current_admin)):
    return [{"fingerprint": "af0392e2", "count": 24, "exception": "RedisConnectionError", "service": "WORKER"}]

@router.get("/logs/system")
async def get_system_logs(admin=Depends(get_current_admin)):
    return [{"service": "FASTAPI", "level": "INFO", "message": "Server started on http://0.0.0.0:3000"}]
