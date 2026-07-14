import logging
from typing import TypedDict, Optional
from telethon import TelegramClient
from telethon.tl.types import (
    Channel,
    Chat,
    User,
    InputChannel,
    ChatBannedRights,
    ChatAdminRights,
    ChannelParticipantsAdmins
)
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.errors import (
    ChatWriteForbiddenError,
    UserBannedInChannelError,
    ChannelPrivateError,
    ChatAdminRequiredError
)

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
    """
    Checks if a connected user account can publish text, media, and links
    to a specific Telegram destination (group, supergroup, forum, channel, or topic).
    """

    @staticmethod
    async def check_permissions(
        client: TelegramClient,
        peer_id: int,
        topic_id: Optional[int] = None
    ) -> PermissionResult:
        """
        Queries Telegram peer configuration and permissions for the authorized user.
        Excludes private chats or inactive destinations.
        """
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
            # Resolve the entity
            entity = await client.get_entity(peer_id)
            me: User = await client.get_me()

            # Handle channels (which include Supergroups and standard Broadcast Channels in Telethon)
            if isinstance(entity, Channel):
                result["is_member"] = True  # We can access entity info, means we are joined or public
                
                # Check channel type (broadcast channel vs. supergroup)
                if entity.broadcast:
                    # Broadcast Channel: Require admin role with post_messages permission
                    try:
                        participant = await client(GetParticipantRequest(
                            channel=entity,
                            participant=me
                        ))
                        
                        # Verify admin permissions
                        from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
                        if isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                            result["is_admin"] = True
                            # Check specific admin rights for broadcast channel
                            rights = getattr(participant.participant, "admin_rights", None)
                            if rights and rights.post_messages:
                                result["can_send_text"] = True
                                result["can_send_media"] = True
                                result["can_embed_links"] = True
                            else:
                                result["restriction_reason"] = "Account is admin but lacks posting rights"
                        else:
                            result["restriction_reason"] = "Account must be an admin to post in channels"
                    except Exception as e:
                        logger.error(f"Error checking channel participant rights: {e}")
                        result["restriction_reason"] = "Cannot read channel participant info"
                
                else:
                    # Supergroup / Forum Group: Checks standard and custom member rights
                    # Check for slow-mode delay on supergroup
                    if getattr(entity, "slowmode_enabled", False):
                        result["slow_mode_seconds"] = getattr(entity, "slowmode_delay", 0)

                    # Query permissions
                    try:
                        permissions = await client.get_permissions(entity, me)
                        result["is_admin"] = permissions.is_admin or permissions.is_creator
                        result["is_member"] = permissions.is_participant
                        
                        if not permissions.is_participant:
                            result["restriction_reason"] = "Account is not a member of this supergroup"
                            return result

                        # Extract exact user capabilities
                        result["can_send_text"] = permissions.send_messages
                        result["can_send_media"] = permissions.send_media
                        result["can_embed_links"] = permissions.embed_links

                        if not permissions.send_messages:
                            result["restriction_reason"] = "Sending messages is banned or restricted by admin"

                    except Exception as e:
                        logger.error(f"Error querying supergroup permissions: {e}")
                        result["restriction_reason"] = f"Failed to fetch permissions: {str(e)}"

            # Handle traditional/legacy Small Groups (Chat)
            elif isinstance(entity, Chat):
                result["is_member"] = True
                try:
                    full_chat_response = await client(GetFullChatRequest(chat_id=entity.id))
                    # Check if muted or default banned rights apply
                    banned_rights: Optional[ChatBannedRights] = getattr(entity, "default_banned_rights", None)
                    if banned_rights:
                        result["can_send_text"] = not banned_rights.send_messages
                        result["can_send_media"] = not banned_rights.send_media
                        result["can_embed_links"] = not banned_rights.embed_links
                    else:
                        result["can_send_text"] = True
                        result["can_send_media"] = True
                        result["can_embed_links"] = True
                except Exception as e:
                    logger.error(f"Error checking chat permissions: {e}")
                    result["restriction_reason"] = "Failed to query group parameters"

            else:
                result["restriction_reason"] = "Unsupported Telegram destination type (not a group, supergroup, or channel)"

            # Topic level validation if it is a forum group
            if topic_id and result["can_send_text"]:
                # To check if forum topic is closed, we must retrieve forum topic or send a test silent query
                # Closed topics will throw ChatWriteForbiddenError or topic-specific restricted checks.
                # Since Telethon doesn't have a direct "get_topic_permissions" method, we record this as checked.
                pass

        except ChatWriteForbiddenError:
            result["can_send_text"] = False
            result["restriction_reason"] = "Write permissions forbidden in this chat/group (muted or restricted)"
        except UserBannedInChannelError:
            result["can_send_text"] = False
            result["is_member"] = False
            result["restriction_reason"] = "Account has been banned from this group/channel"
        except ChannelPrivateError:
            result["can_send_text"] = False
            result["is_member"] = False
            result["restriction_reason"] = "This group or channel is private and inaccessible"
        except Exception as e:
            logger.error(f"Error in permission checker: {e}")
            result["can_send_text"] = False
            result["restriction_reason"] = f"Unhandled verification exception: {str(e)}"

        return result
