from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.enums import ScheduleType

router = APIRouter()

class CampaignWizardSchema(BaseModel):
    name: str
    description: Optional[str] = None
    account_id: int
    template_id: Optional[int] = None
    schedule_type: ScheduleType
    interval_seconds: int = 900
    start_time: datetime
    destinations: List[int]

@router.post("/create-wizard")
async def create_campaign_via_wizard(data: CampaignWizardSchema):
    if data.interval_seconds < 900:
        raise HTTPException(status_code=400, detail="Safe interval limit constraint is 15 minutes to preserve account health.")
    
    return {
        "status": "DRAFT",
        "message": "Campaign wizard draft saved successfully.",
        "next_run_at": data.start_time
    }
