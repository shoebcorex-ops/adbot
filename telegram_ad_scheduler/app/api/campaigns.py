from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.enums import CampaignStatus, ScheduleType

router = APIRouter()

class CreateCampaign(BaseModel):
    name: str
    advertisement_id: int
    account_id: int
    schedule_type: ScheduleType
    interval_seconds: int = 900
    start_time: datetime
    end_time: Optional[datetime] = None
    max_runs: Optional[int] = None
    destinations: List[int]

@router.post("/", status_code=201)
async def create_campaign(campaign: CreateCampaign):
    if campaign.interval_seconds < 900:
        raise HTTPException(status_code=400, detail="Minimum interval between advertisements is 15 minutes (900 seconds) to prevent spam limits.")
    return {
        "status": "created",
        "campaign_name": campaign.name,
        "next_run_at": campaign.start_time
    }
