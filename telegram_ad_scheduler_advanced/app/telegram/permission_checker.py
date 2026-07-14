import logging
from typing import TypedDict, Optional
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.errors import ChatWriteForbiddenError, UserBannedInChannelError, ChannelPrivateError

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
    async def check_permissions(
        client: TelegramClient,
        peer_id: int,
        topic_id: Optional[int] = None
    ) -> PermissionResult:
        result: PermissionResult = {
            "can_send_text": False,
            "can_send_media": False,
            "can_embed_links": False,
            "is_admin": False,
            "is_member": False,
            "slow_mode_seconds": 0,
            "restriction_reason": None
        }
        try:
            entity = await client.get_entity(peer_id)
            me: User = await client.get_me()

            if isinstance(entity, Channel):
                result["is_member"] = True
                if entity.broadcast:
                    try:
                        participant = await client(GetParticipantRequest(channel=entity, participant=me))
                        from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
                        if isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                            result["is_admin"] = True
                            rights = getattr(participant.participant, "admin_rights", None)
                            if rights and rights.post_messages:
                                result["can_send_text"] = True
                                result["can_send_media"] = True
                                result["can_embed_links"] = True
                            else:
                                result["restriction_reason"] = "Account is admin but lacks posting rights"
                        else:
                            result["restriction_reason"] = "Account must be an admin to post in broadcast channels"
                    except Exception as e:
                        logger.error(f"Error checking channel participant rights: {e}")
                        result["restriction_reason"] = "Cannot read channel participant info"
                else:
                    if getattr(entity, "slowmode_enabled", False):
                        result["slow_mode_seconds"] = getattr(entity, "slowmode_delay", 0)

                    try:
                        permissions = await client.get_permissions(entity, me)
                        result["is_admin"] = permissions.is_admin or permissions.is_creator
                        result["is_member"] = permissions.is_participant
                        
                        if not permissions.is_participant:
                            result["restriction_reason"] = "Account is not a member of this supergroup"
                            return result

                        result["can_send_text"] = permissions.send_messages
                        result["can_send_media"] = permissions.send_media
                        result["can_embed_links"] = permissions.embed_links

                        if not permissions.send_messages:
                            result["restriction_reason"] = "Sending messages is restricted in this supergroup"
                    except Exception as e:
                        logger.error(f"Error querying supergroup permissions: {e}")
                        result["restriction_reason"] = f"Failed to fetch permissions: {str(e)}"

            elif isinstance(entity, Chat):
                result["is_member"] = True
                try:
                    full_chat_response = await client(GetFullChatRequest(chat_id=entity.id))
                    banned_rights = getattr(entity, "default_banned_rights", None)
                    if banned_rights:
                        result["can_send_text"] = not banned_rights.send_messages
                        result["can_send_media"] = not banned_rights.send_media
                        result["can_embed_links"] = not banned_rights.embed_links
                    else:
                        result["can_send_text"] = True
                        result["can_send_media"] = True
                        result["can_embed_links"] = True
                except Exception as e:
                    logger.error(f"Error checking legacy group permissions: {e}")
                    result["restriction_reason"] = "Failed to query legacy group parameters"
            else:
                result["restriction_reason"] = "Incompatible peer format"

        except ChatWriteForbiddenError:
            result["can_send_text"] = False
            result["restriction_reason"] = "Write access forbidden (muted or rate-limited by system)"
        except UserBannedInChannelError:
            result["can_send_text"] = False
            result["is_member"] = False
            result["restriction_reason"] = "User has been banned from channel"
        except ChannelPrivateError:
            result["can_send_text"] = False
            result["is_member"] = False
            result["restriction_reason"] = "Destination is private and inaccessible"
        except Exception as e:
            logger.error(f"Permission validation crashed: {e}")
            result["can_send_text"] = False
            result["restriction_reason"] = f"Fatal permissions exception: {str(e)}"

        return result
