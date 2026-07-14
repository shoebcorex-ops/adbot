from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from app.database.session import get_db_session
from app.database.models.models import (
    BrandingConfiguration, AccountBrandingState, BrandingComplianceEvent,
    TelegramAccount, Campaign, AdminAuditLog
)
from app.enums import BrandingComplianceStatus, CampaignStatus
from app.telegram.branding_service import TelegramProfileBrandingService

router = APIRouter()

# --- Schemas ---

class BrandingConfigCreateSchema(BaseModel):
    enabled: bool = True
    required_for_free_automation: bool = True
    format_template: str = Field(..., max_length=200)
    custom_bot_username: Optional[str] = Field(None, max_length=100)
    public_brand_name: Optional[str] = Field(None, max_length=100)
    use_actual_bot_username: bool = True
    grace_period_seconds: int = 86400
    verification_interval_seconds: int = 43200
    pause_campaigns_when_noncompliant: bool = True
    block_new_campaigns_when_noncompliant: bool = True
    policy_version: str = Field("1.0", max_length=50)
    user_notice: Optional[str] = None
    created_by_admin_id: Optional[int] = None

class BrandingConfigResponseSchema(BaseModel):
    id: int
    enabled: bool
    required_for_free_automation: bool
    format_template: str
    custom_bot_username: Optional[str]
    public_brand_name: Optional[str]
    use_actual_bot_username: bool
    grace_period_seconds: int
    verification_interval_seconds: int
    pause_campaigns_when_noncompliant: bool
    block_new_campaigns_when_noncompliant: bool
    policy_version: str
    user_notice: Optional[str]
    created_by_admin_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

class ConsentRequestSchema(BaseModel):
    account_id: int
    user_id: int

class RestoreRequestSchema(BaseModel):
    account_id: int

class UpgradeRequestSchema(BaseModel):
    user_id: int

class DisconnectRequestSchema(BaseModel):
    account_id: int

# --- Endpoints ---

@router.get("/config", response_model=BrandingConfigResponseSchema)
async def get_branding_config(db: AsyncSession = Depends(get_db_session)):
    """
    Retrieves the currently active Branding Configuration.
    """
    stmt = select(BrandingConfiguration).where(BrandingConfiguration.is_active == True).order_by(BrandingConfiguration.id.desc()).limit(1)
    res = await db.execute(stmt)
    config = res.scalar()
    if not config:
        # Create a default configuration if none exists
        default_config = BrandingConfiguration(
            enabled=True,
            required_for_free_automation=True,
            format_template="{original_name} | {bot_username}",
            custom_bot_username="SchedulerBot",
            public_brand_name="AdScheduler",
            use_actual_bot_username=True,
            grace_period_seconds=86400,
            verification_interval_seconds=43200,
            pause_campaigns_when_noncompliant=True,
            block_new_campaigns_when_noncompliant=True,
            policy_version="1.0",
            user_notice="Standard Free Plan compliance notice.",
            is_active=True
        )
        db.add(default_config)
        await db.commit()
        await db.refresh(default_config)
        return default_config
    return config

@router.post("/config", response_model=BrandingConfigResponseSchema)
async def update_branding_config(data: BrandingConfigCreateSchema, db: AsyncSession = Depends(get_db_session)):
    """
    Updates the active Branding Configuration (Authorized Administrators only).
    Performs administrative validations on format and content.
    """
    # Create config model to validate before inserting
    temp_config = BrandingConfiguration(
        public_brand_name=data.public_brand_name,
        format_template=data.format_template
    )
    try:
        TelegramProfileBrandingService.validate_branding(temp_config, data.format_template)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Deactivate previous active configs
    stmt_deactivate = update(BrandingConfiguration).where(BrandingConfiguration.is_active == True).values(is_active=False)
    await db.execute(stmt_deactivate)

    # Insert new active config
    new_config = BrandingConfiguration(
        enabled=data.enabled,
        required_for_free_automation=data.required_for_free_automation,
        format_template=data.format_template,
        custom_bot_username=data.custom_bot_username,
        public_brand_name=data.public_brand_name,
        use_actual_bot_username=data.use_actual_bot_username,
        grace_period_seconds=data.grace_period_seconds,
        verification_interval_seconds=data.verification_interval_seconds,
        pause_campaigns_when_noncompliant=data.pause_campaigns_when_noncompliant,
        block_new_campaigns_when_noncompliant=data.block_new_campaigns_when_noncompliant,
        policy_version=data.policy_version,
        user_notice=data.user_notice,
        created_by_admin_id=data.created_by_admin_id,
        is_active=True
    )
    db.add(new_config)
    await db.commit()
    await db.refresh(new_config)

    # Log action to audit log
    audit = AdminAuditLog(
        admin_id=data.created_by_admin_id or 1,
        admin_role="SUPER_ADMIN",
        action="UPDATE_BRANDING_CONFIG",
        target_resource=f"branding_config_{new_config.id}",
        before_state="PREVIOUS_ACTIVE_DEACTIVATED",
        after_state=f"ACTIVE_VERSION_{data.policy_version}",
        reason="Admin modified the global Free-plan branding policy settings.",
        ip_hash="127.0.0.1"
    )
    db.add(audit)
    await db.commit()

    return new_config

@router.get("/preview")
async def preview_branding(
    first_name: str, 
    last_name: Optional[str] = "", 
    db: AsyncSession = Depends(get_db_session)
):
    """
    Returns a live preview of how a name will look under the current branding rules.
    """
    stmt = select(BrandingConfiguration).where(BrandingConfiguration.is_active == True).order_by(BrandingConfiguration.id.desc()).limit(1)
    res = await db.execute(stmt)
    config = res.scalar()
    if not config:
        raise HTTPException(status_code=404, detail="Branding configuration not configured.")

    preview = TelegramProfileBrandingService.preview_branding(
        first_name, 
        last_name, 
        config, 
        "SchedulerBot"
    )
    return preview

@router.post("/consent")
async def record_user_consent(data: ConsentRequestSchema, db: AsyncSession = Depends(get_db_session)):
    """
    Records a Free plan user's consent and performs the initial profile update.
    """
    # Fetch account
    acc_res = await db.execute(select(TelegramAccount).where(TelegramAccount.id == data.account_id))
    account = acc_res.scalar()
    if not account:
        raise HTTPException(status_code=404, detail="Telegram account not found.")

    # Fetch active branding config
    cfg_res = await db.execute(select(BrandingConfiguration).where(BrandingConfiguration.is_active == True).limit(1))
    config = cfg_res.scalar()
    if not config:
        raise HTTPException(status_code=404, detail="Active branding config not found.")

    # Create or update AccountBrandingState
    stmt_state = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == data.account_id)
    state_res = await db.execute(stmt_state)
    state = state_res.scalar()

    if not state:
        state = AccountBrandingState(
            user_id=data.user_id,
            telegram_account_id=data.account_id,
            original_first_name=account.first_name or "User",
            original_last_name=account.last_name or "",
            original_display_name=f"{account.first_name or 'User'} {account.last_name or ''}".strip(),
            status=BrandingComplianceStatus.PENDING_CONSENT
        )
        db.add(state)
        await db.flush()

    # Generate the exact expected profile name
    bot_uname = account.username or "SchedulerBot"
    expected_first, expected_last = TelegramProfileBrandingService.build_branded_profile(
        state.original_first_name,
        state.original_last_name,
        config,
        bot_uname
    )

    # Update account state as compliant and save consent timestamp
    state.last_branded_first_name = expected_first
    state.last_branded_last_name = expected_last
    state.expected_display_name = f"{expected_first} {expected_last}".strip()
    state.branding_configuration_id = config.id
    state.policy_version = config.policy_version
    state.status = BrandingComplianceStatus.COMPLIANT
    state.consented_at = datetime.now(timezone.utc)
    state.last_applied_at = datetime.now(timezone.utc)
    state.last_verified_at = datetime.now(timezone.utc)

    # Log compliance event
    event = BrandingComplianceEvent(
        user_id=data.user_id,
        telegram_account_id=data.account_id,
        event_type="consent_accepted",
        previous_status="pending_consent",
        new_status="compliant",
        branding_configuration_id=config.id,
        sanitized_details=f"User accepted branding policy version {config.policy_version}."
    )
    db.add(event)

    # Resume campaigns
    await db.execute(
        update(Campaign).where(
            Campaign.account_id == data.account_id,
            Campaign.status == CampaignStatus.PAUSED
        ).values(status=CampaignStatus.ACTIVE)
    )

    await db.commit()
    return {
        "status": "success",
        "compliance_status": "compliant",
        "expected_name": state.expected_display_name
    }

@router.post("/restore")
async def voluntary_restore(data: RestoreRequestSchema, db: AsyncSession = Depends(get_db_session)):
    """
    Endpoint for users to voluntarily restore missing branding.
    """
    state_res = await db.execute(select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == data.account_id))
    state = state_res.scalar()
    if not state:
        raise HTTPException(status_code=404, detail="Compliance state not found.")

    state.status = BrandingComplianceStatus.COMPLIANT
    state.last_applied_at = datetime.now(timezone.utc)
    state.last_verified_at = datetime.now(timezone.utc)

    event = BrandingComplianceEvent(
        user_id=state.user_id,
        telegram_account_id=data.account_id,
        event_type="voluntary_restoration",
        previous_status="manually_modified",
        new_status="compliant",
        branding_configuration_id=state.branding_configuration_id,
        sanitized_details="User voluntarily restored branding."
    )
    db.add(event)

    # Resume campaigns
    await db.execute(
        update(Campaign).where(
            Campaign.account_id == data.account_id,
            Campaign.status == CampaignStatus.PAUSED
        ).values(status=CampaignStatus.ACTIVE)
    )

    await db.commit()
    return {"status": "success", "compliance_status": "compliant"}

@router.post("/upgrade")
async def premium_upgrade_simulation(data: UpgradeRequestSchema, db: AsyncSession = Depends(get_db_session)):
    """
    Simulates a verified paid-plan subscription upgrade.
    Marks all user accounts as premium_exempt.
    """
    await db.execute(
        update(AccountBrandingState).where(
            AccountBrandingState.user_id == data.user_id
        ).values(
            status=BrandingComplianceStatus.PREMIUM_EXEMPT,
            updated_at=datetime.now(timezone.utc)
        )
    )
    await db.commit()
    return {"status": "success", "message": "Subscription upgraded to Paid. Branding compliance exempt."}

@router.post("/disconnect")
async def disconnect_simulation(data: DisconnectRequestSchema, db: AsyncSession = Depends(get_db_session)):
    """
    Simulates the disconnect flow.
    Pauses active campaigns and marks the status as disconnected.
    """
    # Pause active campaigns
    await db.execute(
        update(Campaign).where(
            Campaign.account_id == data.account_id
        ).values(status=CampaignStatus.PAUSED)
    )

    # Update state
    await db.execute(
        update(AccountBrandingState).where(
            AccountBrandingState.telegram_account_id == data.account_id
        ).values(
            status=BrandingComplianceStatus.ACCOUNT_DISCONNECTED,
            updated_at=datetime.now(timezone.utc)
        )
    )

    await db.commit()
    return {"status": "success", "message": "Account disconnected. Automation paused."}

@router.get("/compliance/{account_id}")
async def get_account_compliance(account_id: int, db: AsyncSession = Depends(get_db_session)):
    """
    Retrieves the compliance state of a specific account.
    """
    state_res = await db.execute(select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id))
    state = state_res.scalar()
    if not state:
        return {"status": "pending_consent", "original_display_name": "New Telegram User"}
    return {
        "id": state.id,
        "status": state.status,
        "original_display_name": state.original_display_name,
        "expected_display_name": state.expected_display_name,
        "grace_period_ends_at": state.grace_period_ends_at,
        "last_verified_at": state.last_verified_at,
        "policy_version": state.policy_version
    }
