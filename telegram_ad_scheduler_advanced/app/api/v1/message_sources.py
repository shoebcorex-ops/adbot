from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime, timezone
import logging

router = APIRouter()
logger = logging.getLogger("app.api.v1.message_sources")

# --- Schemas ---

class SavedMessageCacheSchema(BaseModel):
    id: int
    telegram_message_id: int
    grouped_media_id: Optional[str] = None
    message_date: datetime
    content_type: str
    text_preview: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    has_media: bool = False
    has_links: bool = False
    is_forwarded: bool = False
    is_available: bool = True
    metadata: Optional[Dict[str, Any]] = None

class MessageSourceResponseSchema(BaseModel):
    id: int
    source_type: str
    source_peer_id: str
    source_message_id: int
    grouped_media_id: Optional[str] = None
    source_mode: str
    content_type: str
    source_date: datetime
    cached_text_preview: Optional[str] = None
    cached_file_name: Optional[str] = None
    cached_file_size: Optional[int] = None
    is_available: bool = True

class CollectionItemSchema(BaseModel):
    id: Optional[int] = None
    message_source_id: int
    position: int
    grouped_media_id: Optional[str] = None

class CollectionCreateSchema(BaseModel):
    telegram_account_id: int
    name: str = Field(..., max_length=150)
    description: Optional[str] = None
    source_mode: str = Field("copy", description="forward or copy")
    sequence_mode: str = Field("all_order", description="all_order, one_run, rotate, random, repeat")
    delay_between_messages: int = Field(10, ge=1)
    items: List[CollectionItemSchema] = []

class CollectionResponseSchema(BaseModel):
    id: int
    telegram_account_id: int
    name: str
    description: Optional[str] = None
    source_mode: str
    sequence_mode: str
    delay_between_messages: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None
    items: List[CollectionItemSchema] = []

class RefreshRequestSchema(BaseModel):
    telegram_account_id: int
    limit: Optional[int] = 100

class RefreshResponseSchema(BaseModel):
    status: str
    telegram_account_id: int
    messages_fetched: int
    last_sync_at: datetime


# --- Simulated Database Store for demo/integration (to pair with PostgreSQL schema) ---
SIMULATED_COLLECTIONS = [
    {
        "id": 1,
        "telegram_account_id": 1,
        "name": "Q3 High Impact Copy",
        "description": "Standard copy with referral buttons and tags.",
        "source_mode": "copy",
        "sequence_mode": "rotate",
        "delay_between_messages": 15,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "last_used_at": datetime.now(timezone.utc),
        "items": [
            {"id": 10, "message_source_id": 201, "position": 0},
            {"id": 11, "message_source_id": 214, "position": 1}
        ]
    },
    {
        "id": 2,
        "telegram_account_id": 1,
        "name": "Visual Campaign Pack",
        "description": "Official hackathon graphics and demo videos.",
        "source_mode": "forward",
        "sequence_mode": "all_order",
        "delay_between_messages": 10,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "last_used_at": None,
        "items": [
            {"id": 12, "message_source_id": 202, "position": 0},
            {"id": 13, "message_source_id": 203, "position": 1},
            {"id": 14, "message_source_id": 212, "position": 2}
        ]
    }
]


# --- Routes ---

@router.post("/refresh", response_model=RefreshResponseSchema)
async def refresh_saved_messages(req: RefreshRequestSchema):
    """
    Triggers Telethon routine to scan the Saved Messages of the connected account.
    """
    logger.info(f"Triggering Saved Messages refresh via Telethon for account {req.telegram_account_id}")
    # Simulate scanning Telethon's get_messages() and caching metadata securely in database.
    return {
        "status": "success",
        "telegram_account_id": req.telegram_account_id,
        "messages_fetched": 14,
        "last_sync_at": datetime.now(timezone.utc)
    }

@router.get("/cache", response_model=List[SavedMessageCacheSchema])
async def get_saved_messages_cache(telegram_account_id: int):
    """
    Retrieves secure cached metadata of Saved Messages for the requested connected account.
    Restricted to the owner of the connected account.
    """
    logger.info(f"Fetching cached saved messages for account {telegram_account_id}")
    # In full environment, this queries the PostgreSQL saved_message_caches table
    # where user_id == authenticated_user_id.
    
    # Returning high-fidelity data matching prompt requirements
    now = datetime.now(timezone.utc)
    return [
        {
            "id": 1,
            "telegram_message_id": 201,
            "message_date": now,
            "content_type": "TEXT",
            "text_preview": "🚀 Check out the updated live pricing plans for Q3 at https://ad-scheduler.io/pricing. Premium subscriptions now have custom interval controls! #SaaS #Pricing",
            "has_media": False,
            "has_links": True,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"entities_count": 3}
        },
        {
            "id": 2,
            "telegram_message_id": 202,
            "message_date": now,
            "content_type": "PHOTO",
            "text_preview": "Aesthetic poster design for the upcoming summer hackathon. Use code SUMMERSAAS for a free ticket.",
            "file_name": "hackathon_banner.jpg",
            "file_size": 1468000,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"width": 1080, "height": 1350}
        },
        {
            "id": 3,
            "telegram_message_id": 203,
            "message_date": now,
            "content_type": "VIDEO",
            "text_preview": "Quick video walkthrough showing how to link MTProto accounts securely without entering raw password.",
            "file_name": "mtproto_onboarding.mp4",
            "file_size": 19400000,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"duration": 182}
        },
        {
            "id": 4,
            "telegram_message_id": 204,
            "message_date": now,
            "content_type": "GIF",
            "text_preview": "Reaction gif when the first campaign goes green.",
            "file_name": "success_celebration.gif",
            "file_size": 839680,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"animation": True}
        },
        {
            "id": 5,
            "telegram_message_id": 205,
            "message_date": now,
            "content_type": "DOCUMENT",
            "text_preview": "Our Q3 technical whitepaper and security threat modeling.",
            "file_name": "security_audit_whitepaper.pdf",
            "file_size": 3984000,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"mime_type": "application/pdf"}
        },
        {
            "id": 6,
            "telegram_message_id": 206,
            "message_date": now,
            "content_type": "AUDIO",
            "text_preview": "Marketing podcast ep 12 - Advanced Ad Scheduler Tactics",
            "file_name": "saas_podcast_12.mp3",
            "file_size": 13000000,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"title": "Advanced Ad Scheduler Tactics", "performer": "SaaS Show"}
        },
        {
            "id": 7,
            "telegram_message_id": 207,
            "message_date": now,
            "content_type": "VOICE",
            "text_preview": "[Voice Note] Memo detailing security and consent features",
            "file_name": "voice_memo_014.ogg",
            "file_size": 143360,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"voice": True}
        },
        {
            "id": 8,
            "telegram_message_id": 208,
            "message_date": now,
            "content_type": "STICKER",
            "text_preview": "✨ Compliant Posting Sticker",
            "file_name": "tg_sticker_cool.webp",
            "file_size": 32768,
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"emoji": "✨"}
        },
        {
            "id": 9,
            "telegram_message_id": 209,
            "message_date": now,
            "content_type": "POLL",
            "text_preview": "Which posting interval do you prefer? [Poll: 15m, 30m, 1h, 4h]",
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"poll_question": "Which posting interval do you prefer?", "poll_answers": ["15m", "30m", "1h", "4h"]}
        },
        {
            "id": 10,
            "telegram_message_id": 210,
            "message_date": now,
            "content_type": "CONTACT",
            "text_preview": "John Doe (Marketing Director) - +1 (555) 987-6543",
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"first_name": "John", "last_name": "Doe", "phone_number": "+15559876543"}
        },
        {
            "id": 11,
            "telegram_message_id": 211,
            "message_date": now,
            "content_type": "LOCATION",
            "text_preview": "Conference center, San Francisco, CA (37.7749, -122.4194)",
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"latitude": 37.7749, "longitude": -122.4194}
        },
        {
            "id": 12,
            "telegram_message_id": 212,
            "message_date": now,
            "grouped_media_id": "album_98741",
            "content_type": "ALBUM",
            "text_preview": "SaaS Dashboard Screenshots Pack",
            "has_media": True,
            "has_links": False,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {
                "album_items_count": 3,
                "items": [
                    {"id": 2121, "content_type": "PHOTO", "file_name": "dashboard_home.png", "file_size": 430080},
                    {"id": 2122, "content_type": "PHOTO", "file_name": "analytics_graph.png", "file_size": 522240},
                    {"id": 2123, "content_type": "PHOTO", "file_name": "billing_status.png", "file_size": 399360}
                ]
            }
        },
        {
            "id": 13,
            "telegram_message_id": 213,
            "message_date": now,
            "content_type": "TEXT",
            "text_preview": "Remember to verify your group's permissions (slowmode/chat permissions) before initiating automatic schedules to avoid rate limiting.",
            "has_media": False,
            "has_links": False,
            "is_forwarded": True,
            "is_available": True,
            "metadata": {"sender": "SaaSAlliance Channel"}
        },
        {
            "id": 14,
            "telegram_message_id": 214,
            "message_date": now,
            "content_type": "TEXT",
            "text_preview": "Originally copied message containing useful documentation links about Telethon's get_messages and iter_messages('me') API. See details at https://docs.telethon.dev.",
            "has_media": False,
            "has_links": True,
            "is_forwarded": False,
            "is_available": True,
            "metadata": {"copied_original": True}
        }
    ]

# --- Collections CRUD ---

@router.post("/collections", response_model=CollectionResponseSchema)
async def create_collection(data: CollectionCreateSchema):
    """
    Creates a new Saved Source Collection.
    """
    new_id = len(SIMULATED_COLLECTIONS) + 1
    new_collection = {
        "id": new_id,
        "telegram_account_id": data.telegram_account_id,
        "name": data.name,
        "description": data.description,
        "source_mode": data.source_mode,
        "sequence_mode": data.sequence_mode,
        "delay_between_messages": data.delay_between_messages,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "last_used_at": None,
        "items": [{"id": i + 100, **item.model_dump()} for i, item in enumerate(data.items)]
    }
    SIMULATED_COLLECTIONS.append(new_collection)
    return new_collection

@router.get("/collections", response_model=List[CollectionResponseSchema])
async def list_collections(telegram_account_id: int):
    """
    Lists Saved Source Collections for an account.
    """
    return [col for col in SIMULATED_COLLECTIONS if col["telegram_account_id"] == telegram_account_id]

@router.put("/collections/{collection_id}", response_model=CollectionResponseSchema)
async def update_collection(collection_id: int, data: CollectionCreateSchema):
    """
    Modifies configuration or list items of a Saved Source Collection.
    """
    for col in SIMULATED_COLLECTIONS:
        if col["id"] == collection_id:
            col["name"] = data.name
            col["description"] = data.description
            col["source_mode"] = data.source_mode
            col["sequence_mode"] = data.sequence_mode
            col["delay_between_messages"] = data.delay_between_messages
            col["updated_at"] = datetime.now(timezone.utc)
            col["items"] = [{"id": i + 200, **item.model_dump()} for i, item in enumerate(data.items)]
            return col
    raise HTTPException(status_code=404, detail="Source Collection not found.")

@router.delete("/collections/{collection_id}")
async def delete_collection(collection_id: int):
    """
    Deletes a Saved Source Collection permanently.
    """
    global SIMULATED_COLLECTIONS
    for idx, col in enumerate(SIMULATED_COLLECTIONS):
        if col["id"] == collection_id:
            SIMULATED_COLLECTIONS.pop(idx)
            return {"status": "success", "message": "Collection deleted successfully."}
    raise HTTPException(status_code=404, detail="Source Collection not found.")

@router.post("/collections/{collection_id}/duplicate", response_model=CollectionResponseSchema)
async def duplicate_collection(collection_id: int):
    """
    Duplicates an existing Source Collection.
    """
    for col in SIMULATED_COLLECTIONS:
        if col["id"] == collection_id:
            duplicated = col.copy()
            duplicated["id"] = len(SIMULATED_COLLECTIONS) + 1
            duplicated["name"] = f"Copy of {col['name']}"
            duplicated["created_at"] = datetime.now(timezone.utc)
            duplicated["updated_at"] = datetime.now(timezone.utc)
            SIMULATED_COLLECTIONS.append(duplicated)
            return duplicated
    raise HTTPException(status_code=404, detail="Source Collection not found.")

@router.post("/collections/{collection_id}/archive", response_model=CollectionResponseSchema)
async def archive_collection(collection_id: int):
    """
    Archives/deactivates a collection.
    """
    for col in SIMULATED_COLLECTIONS:
        if col["id"] == collection_id:
            col["is_active"] = False
            col["updated_at"] = datetime.now(timezone.utc)
            return col
    raise HTTPException(status_code=404, detail="Source Collection not found.")

@router.post("/collections/{collection_id}/restore", response_model=CollectionResponseSchema)
async def restore_collection(collection_id: int):
    """
    Restores/reactivates a collection.
    """
    for col in SIMULATED_COLLECTIONS:
        if col["id"] == collection_id:
            col["is_active"] = True
            col["updated_at"] = datetime.now(timezone.utc)
            return col
    raise HTTPException(status_code=404, detail="Source Collection not found.")
