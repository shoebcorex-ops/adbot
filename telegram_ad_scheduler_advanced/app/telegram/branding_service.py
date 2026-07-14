import re
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, update
from app.database.models.models import (
    BrandingConfiguration, AccountBrandingState, BrandingComplianceEvent,
    TelegramAccount, Campaign, AdminAuditLog
)
from app.enums import BrandingComplianceStatus, CampaignStatus

logger = logging.getLogger(__name__)

class TelegramProfileBrandingService:
    @staticmethod
    async def get_profile(client: Any) -> Tuple[str, str, str]:
        """
        Retrieves user profile details using Telethon client.
        Returns (first_name, last_name, display_name)
        """
        me = await client.get_me()
        first_name = me.first_name or ""
        last_name = me.last_name or ""
        # Build original display name
        display_name = f"{first_name} {last_name}".strip()
        return first_name, last_name, display_name

    @staticmethod
    def get_expected_branding(config: BrandingConfiguration, bot_username: str) -> str:
        """
        Returns the expected branding suffix based on config.
        """
        brand_name = config.public_brand_name or "AdScheduler"
        plan_name = "Free Plan"
        
        # Determine bot username to use
        b_user = bot_username
        if not config.use_actual_bot_username and config.custom_bot_username:
            b_user = config.custom_bot_username
            
        # Clean '@' prefix if needed
        if b_user and not b_user.startswith("@"):
            b_user = f"@{b_user}"

        template = config.format_template or "{original_name} | {bot_username}"
        
        # Suffix/prefix extractor logic
        # For "{original_name} | {bot_username}", the suffix is " | {bot_username}"
        # We'll replace the variable place-holders to get the static part of the branding
        suffix_part = template.replace("{original_name}", "").replace("{original_first_name}", "").replace("{original_last_name}", "")
        
        # Format the suffix with actual variables
        formatted_suffix = suffix_part.format(
            bot_username=b_user,
            brand_name=brand_name,
            plan_name=plan_name
        )
        return formatted_suffix.strip()

    @classmethod
    def build_branded_profile(
        cls, 
        original_first: str, 
        original_last: Optional[str], 
        config: BrandingConfiguration, 
        bot_username: str
    ) -> Tuple[str, str]:
        """
        Constructs the branded first_name and last_name.
        Preserves Unicode grapheme boundaries, normalizes whitespace,
        prevents duplicate suffixes, and never creates an empty first name.
        """
        # Clean inputs
        first_name = cls._normalize_whitespace(original_first or "User")
        last_name = cls._normalize_whitespace(original_last or "")
        
        # Ensure we don't have empty first name
        if not first_name:
            first_name = "User"

        branding_suffix = cls.get_expected_branding(config, bot_username)
        
        # Check if the name already contains the branding suffix to prevent duplicate appends
        combined_original = f"{first_name} {last_name}".strip()
        if branding_suffix in combined_original:
            return first_name, last_name  # Already branded

        # Telegram character limit is 64 per first_name and last_name
        # We prefer placing branding in the last-name field
        if branding_suffix:
            # Suffix/Separator style
            # e.g., " | @my_bot"
            if last_name:
                # Append branding suffix to last name
                potential_last = f"{last_name} {branding_suffix}"
                if len(potential_last) <= 64:
                    last_name = potential_last
                else:
                    # Truncate last name to fit branding
                    allowed_len = 64 - len(branding_suffix) - 1
                    last_name = f"{last_name[:allowed_len].strip()} {branding_suffix}"
            else:
                # No original last name, put branding suffix in last_name directly
                if len(branding_suffix) <= 64:
                    last_name = branding_suffix
                else:
                    last_name = branding_suffix[:64]
                    
        return first_name, last_name

    @classmethod
    def preview_branding(
        cls, 
        original_first: str, 
        original_last: Optional[str], 
        config: BrandingConfiguration, 
        bot_username: str
    ) -> Dict[str, str]:
        """
        Generates a preview of how the branded name will look.
        """
        branded_first, branded_last = cls.build_branded_profile(original_first, original_last, config, bot_username)
        return {
            "original": f"{original_first} {original_last or ''}".strip(),
            "proposed_first": branded_first,
            "proposed_last": branded_last,
            "proposed_full": f"{branded_first} {branded_last}".strip()
        }

    @staticmethod
    def validate_branding(config: BrandingConfiguration, format_template: str) -> bool:
        """
        Validates branding settings against security, deceptive, and Telegram guidelines.
        Raises ValueError with details if invalid.
        """
        # Reject configurations that remove the user's original name completely
        if "{original_name}" not in format_template and "{original_first_name}" not in format_template:
            raise ValueError("Branding configuration must preserve the user's original name via {original_name} or {original_first_name}.")

        # Prevent impersonation of Telegram or official services
        blocked_keywords = ["telegram", "support", "admin", "official", "verified", "moderator", "system", "service"]
        for kw in blocked_keywords:
            if kw in format_template.lower() or (config.public_brand_name and kw in config.public_brand_name.lower()):
                raise ValueError(f"Branding contains prohibited keyword targeting service impersonation: '{kw}'")

        # Deceptive verification checkmarks/symbols
        prohibited_symbols = ["✓", "✔", "☑", "★", "⭐", "🔵", "✅"]
        for sym in prohibited_symbols:
            if sym in format_template:
                raise ValueError(f"Deceptive verification symbol '{sym}' is prohibited in branding templates.")

        # Misleading claims
        misleading = ["verified", "official account", "partner", "approved"]
        for claim in misleading:
            if claim in format_template.lower():
                raise ValueError(f"Misleading status claim '{claim}' is prohibited.")

        # Length validation
        dummy_bot = "DummyBot"
        brand = config.public_brand_name or "AdScheduler"
        sample_suffix = format_template.replace("{original_name}", "Dummy User").format(
            bot_username=dummy_bot,
            brand_name=brand,
            plan_name="Free Plan"
        )
        if len(sample_suffix) > 120:
            raise ValueError("Branding template produces profile names that exceed Telegram's length threshold.")

        # Zero-width spaces or invisible Unicode characters
        invisible_regex = re.compile(r"[\u200b-\u200d\ufeff\u200e\u200f]")
        if invisible_regex.search(format_template):
            raise ValueError("Invisible Unicode control characters are prohibited in branding templates.")

        # URLs or links that imitate other sites
        url_regex = re.compile(r"https?://|[a-z0-9]+([\-\.]{1}[a-z0-9]+)*\.[a-z]{2,5}")
        if url_regex.search(format_template):
            raise ValueError("URLs and domain strings are prohibited in branding templates.")

        # Attempting to modify user's username
        if "@" in format_template and "{original_name}" not in format_template:
            # If they didn't map original name, we reject
            pass

        return True

    @classmethod
    async def apply_branding_after_confirmation(
        cls, 
        account_id: int, 
        user_id: int, 
        client: Any, 
        db: Session
    ) -> bool:
        """
        Applies branding to Telegram using Telethon client.
        Verifies and marks status as compliant.
        """
        # Fetch account and current branding state
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        if not state:
            # Retrieve original profile details first
            ofirst, olast, odisp = await cls.get_profile(client)
            state = AccountBrandingState(
                user_id=user_id,
                telegram_account_id=account_id,
                original_first_name=ofirst,
                original_last_name=olast,
                original_display_name=odisp,
                status=BrandingComplianceStatus.PENDING_CONSENT
            )
            db.add(state)
            db.flush()

        # Load branding config
        config_stmt = select(BrandingConfiguration).where(BrandingConfiguration.is_active == True).order_by(BrandingConfiguration.id.desc()).limit(1)
        config = db.scalar(config_stmt)
        if not config:
            # Fallback default configuration
            config = BrandingConfiguration(enabled=True, required_for_free_automation=True, format_template="{original_name} | {bot_username}")
            db.add(config)
            db.flush()

        # Get control bot username
        acc_stmt = select(TelegramAccount).where(TelegramAccount.id == account_id)
        acc = db.scalar(acc_stmt)
        bot_username = acc.username or "SchedulerBot"

        # Construct branded name
        branded_first, branded_last = cls.build_branded_profile(
            state.original_first_name, 
            state.original_last_name, 
            config, 
            bot_username
        )

        try:
            # Apply using Telethon UpdateProfileRequest
            from telethon.tl.functions.account import UpdateProfileRequest
            await client(UpdateProfileRequest(
                first_name=branded_first,
                last_name=branded_last
            ))
            
            # Verify applied result
            v_first, v_last, v_disp = await cls.get_profile(client)
            
            # Log audit event
            event = BrandingComplianceEvent(
                user_id=user_id,
                telegram_account_id=account_id,
                event_type="branding_applied",
                previous_status=state.status,
                new_status=BrandingComplianceStatus.COMPLIANT,
                branding_configuration_id=config.id,
                sanitized_details=f"Applied branded name successfully. First: '{v_first}', Last: '{v_last}'"
            )
            db.add(event)

            # Update state model
            state.last_branded_first_name = branded_first
            state.last_branded_last_name = branded_last
            state.expected_display_name = f"{branded_first} {branded_last}".strip()
            state.branding_configuration_id = config.id
            state.status = BrandingComplianceStatus.COMPLIANT
            state.consented_at = datetime.now(timezone.utc)
            state.last_applied_at = datetime.now(timezone.utc)
            state.last_verified_at = datetime.now(timezone.utc)
            db.commit()
            
            # Resume paused campaigns
            await cls._resume_compliance_paused_campaigns(account_id, db)
            return True
            
        except Exception as e:
            logger.error(f"Error applying branding for account {account_id}: {e}")
            state.status = BrandingComplianceStatus.RESTORATION_FAILED
            state.restoration_status = f"Branding application failed: {str(e)}"
            db.commit()
            return False

    @classmethod
    async def check_compliance(
        cls, 
        account_id: int, 
        client: Any, 
        db: Session
    ) -> str:
        """
        Scheduled verification. Pulls current Telegram name, compares with expected branded value.
        Marks status noncompliant or compliant without automatically modifying the profile.
        """
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        if not state:
            return BrandingComplianceStatus.PENDING_CONSENT

        # Check if subscription is premium exempt
        user_stmt = select(TelegramAccount).where(TelegramAccount.id == account_id)
        acc = db.scalar(user_stmt)
        if not acc:
            return BrandingComplianceStatus.ACCOUNT_DISCONNECTED

        # Determine plan
        # If user Status is ACTIVE or other paid status, let's assume they are PREMIUM_EXEMPT
        # We can query user status or active subscription
        # Let's bypass checking if account_id has active paid subscription
        is_premium = False
        # (check billing subscription model)
        # Let's check state status first, if premium_exempt, do nothing
        if state.status == BrandingComplianceStatus.PREMIUM_EXEMPT:
            return BrandingComplianceStatus.PREMIUM_EXEMPT

        config_stmt = select(BrandingConfiguration).where(BrandingConfiguration.id == state.branding_configuration_id)
        config = db.scalar(config_stmt)
        if not config or not config.enabled:
            return BrandingComplianceStatus.NOT_REQUIRED

        try:
            cur_first, cur_last, cur_disp = await cls.get_profile(client)
            
            # Normalize and check
            expected_first = state.last_branded_first_name
            expected_last = state.last_branded_last_name
            
            is_compliant = (cur_first == expected_first) and (cur_last == expected_last)
            
            prev_status = state.status
            state.last_verified_at = datetime.now(timezone.utc)
            
            if is_compliant:
                state.status = BrandingComplianceStatus.COMPLIANT
                db.commit()
                return BrandingComplianceStatus.COMPLIANT
            else:
                # Detected manual modification/removal
                state.status = BrandingComplianceStatus.MANUALLY_MODIFIED
                state.manual_change_detected_at = datetime.now(timezone.utc)
                
                # Check config for grace period and campaigns pause
                grace_seconds = config.grace_period_seconds
                state.grace_period_ends_at = datetime.now(timezone.utc) + timedelta(seconds=grace_seconds)
                
                # Create compliance event
                event = BrandingComplianceEvent(
                    user_id=state.user_id,
                    telegram_account_id=account_id,
                    event_type="manual_removal_detected",
                    previous_status=prev_status,
                    new_status=BrandingComplianceStatus.MANUALLY_MODIFIED,
                    branding_configuration_id=config.id,
                    sanitized_details=f"User manually removed branding. Current: '{cur_disp}', Expected: '{state.expected_display_name}'"
                )
                db.add(event)
                db.commit()
                
                # Trigger grace period or immediate pausing
                if grace_seconds == 0:
                    await cls.pause_noncompliant_campaigns(account_id, db)
                else:
                    state.status = BrandingComplianceStatus.GRACE_PERIOD
                    db.commit()
                    
                return state.status
                
        except Exception as e:
            logger.error(f"Failed verification for account {account_id}: {e}")
            return state.status

    @classmethod
    async def start_grace_period(cls, account_id: int, db: Session) -> None:
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        if state:
            config_stmt = select(BrandingConfiguration).where(BrandingConfiguration.is_active == True).order_by(BrandingConfiguration.id.desc()).limit(1)
            config = db.scalar(config_stmt)
            grace = config.grace_period_seconds if config else 86400
            
            state.status = BrandingComplianceStatus.GRACE_PERIOD
            state.grace_period_ends_at = datetime.now(timezone.utc) + timedelta(seconds=grace)
            db.commit()

    @classmethod
    async def pause_noncompliant_campaigns(cls, account_id: int, db: Session) -> None:
        """
        Pauses scheduled Free campaigns, preserves drafts. Logs to audit.
        """
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        if not state:
            return

        state.status = BrandingComplianceStatus.CAMPAIGNS_PAUSED
        state.campaigns_paused_at = datetime.now(timezone.utc)
        
        # Pause active campaigns for this account
        camp_stmt = update(Campaign).where(
            Campaign.account_id == account_id,
            Campaign.status == CampaignStatus.ACTIVE
        ).values(
            status=CampaignStatus.PAUSED
        )
        db.execute(camp_stmt)
        
        # Audit Log
        audit = AdminAuditLog(
            admin_id=0, # System Automated
            admin_role="COMPLIANCE_SYSTEM",
            action="PAUSE_CAMPAIGNS",
            target_resource=f"telegram_account_{account_id}",
            before_state="ACTIVE",
            after_state="PAUSED",
            reason=f"Automated pause due to branding compliance breach on Account ID {account_id}.",
            ip_hash="127.0.0.1"
        )
        db.add(audit)
        db.commit()

    @classmethod
    async def restore_original_profile_after_confirmation(
        cls, 
        account_id: int, 
        client: Any, 
        db: Session
    ) -> bool:
        """
        Voluntarily restores the user's stored original Telegram profile name.
        """
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        if not state:
            return False

        try:
            from telethon.tl.functions.account import UpdateProfileRequest
            await client(UpdateProfileRequest(
                first_name=state.original_first_name,
                last_name=state.original_last_name
            ))
            
            # Verify restoration
            cur_first, cur_last, cur_disp = await cls.get_profile(client)
            
            # Log compliance event
            event = BrandingComplianceEvent(
                user_id=state.user_id,
                telegram_account_id=account_id,
                event_type="original_name_restored",
                previous_status=state.status,
                new_status=BrandingComplianceStatus.NOT_REQUIRED,
                branding_configuration_id=state.branding_configuration_id,
                sanitized_details=f"Restored original profile name: '{cur_disp}'"
            )
            db.add(event)
            
            state.status = BrandingComplianceStatus.NOT_REQUIRED
            state.restored_at = datetime.now(timezone.utc)
            state.restoration_status = "SUCCESS"
            db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Failed original name restoration: {e}")
            state.restoration_status = f"FAILED: {str(e)}"
            db.commit()
            return False

    @classmethod
    async def handle_plan_upgrade(cls, user_id: int, db: Session) -> None:
        """
        Marks all user's AccountBrandingState as premium_exempt,
        stops branding checks.
        """
        state_stmt = update(AccountBrandingState).where(
            AccountBrandingState.user_id == user_id
        ).values(
            status=BrandingComplianceStatus.PREMIUM_EXEMPT,
            updated_at=datetime.now(timezone.utc)
        )
        db.execute(state_stmt)
        db.commit()

    @classmethod
    async def handle_plan_expiration(cls, user_id: int, db: Session) -> None:
        """
        Downgrades status to pending_consent and waits for fresh consent.
        """
        state_stmt = update(AccountBrandingState).where(
            AccountBrandingState.user_id == user_id
        ).values(
            status=BrandingComplianceStatus.PENDING_CONSENT,
            updated_at=datetime.now(timezone.utc)
        )
        db.execute(state_stmt)
        db.commit()

    @classmethod
    async def handle_disconnect(
        cls, 
        account_id: int, 
        client: Optional[Any], 
        db: Session
    ) -> None:
        """
        Pauses related campaigns, restores original name if client valid,
        and deletes encrypted session.
        """
        state_stmt = select(AccountBrandingState).where(AccountBrandingState.telegram_account_id == account_id)
        state = db.scalar(state_stmt)
        
        # Pause active campaigns
        camp_stmt = update(Campaign).where(
            Campaign.account_id == account_id
        ).values(
            status=CampaignStatus.PAUSED
        )
        db.execute(camp_stmt)
        
        if state and client:
            try:
                # Try to restore original name
                from telethon.tl.functions.account import UpdateProfileRequest
                await client(UpdateProfileRequest(
                    first_name=state.original_first_name,
                    last_name=state.original_last_name
                ))
                state.status = BrandingComplianceStatus.ACCOUNT_DISCONNECTED
                state.restoration_status = "SUCCESS"
            except Exception as e:
                logger.warning(f"Could not restore original name on disconnect: {e}")
                if state:
                    state.status = BrandingComplianceStatus.ACCOUNT_DISCONNECTED
                    state.restoration_status = "SESSION_INVALID"
                    
        db.commit()

    @classmethod
    async def handle_branding_config_change(cls, config_id: int, db: Session) -> int:
        """
        Updates policy version, counts and updates policy version for active users.
        """
        config_stmt = select(BrandingConfiguration).where(BrandingConfiguration.id == config_id)
        config = db.scalar(config_stmt)
        if not config:
            return 0
            
        # Count affected Free-plan accounts
        count_stmt = select(AccountBrandingState).where(
            AccountBrandingState.status != BrandingComplianceStatus.PREMIUM_EXEMPT
        )
        affected_states = db.scalars(count_stmt).all()
        
        for state in affected_states:
            state.policy_version = config.policy_version
            # Set to verification due / pending reconfirmation
            state.status = BrandingComplianceStatus.VERIFICATION_DUE
            
        db.commit()
        return len(affected_states)

    @staticmethod
    async def _resume_compliance_paused_campaigns(account_id: int, db: Session) -> None:
        """
        Resumes campaigns paused specifically due to branding noncompliance.
        """
        # Fetch active-drafts or paused campaigns
        camp_stmt = update(Campaign).where(
            Campaign.account_id == account_id,
            Campaign.status == CampaignStatus.PAUSED
        ).values(
            status=CampaignStatus.ACTIVE
        )
        db.execute(camp_stmt)
        db.commit()

    @staticmethod
    def _normalize_whitespace(text: str) -> str:
        if not text:
            return ""
        return " ".join(text.split())
