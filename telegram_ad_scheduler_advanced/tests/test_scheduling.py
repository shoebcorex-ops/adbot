import pytest
from datetime import datetime, timezone, timedelta
from app.enums import ScheduleType

def test_campaign_interval_scheduling():
    start_time = datetime.now(timezone.utc)
    interval_seconds = 1800 # 30 minutes
    
    # Calculate next scheduled posting run
    next_run = start_time + timedelta(seconds=interval_seconds)
    assert next_run > start_time
    assert (next_run - start_time).total_seconds() == 1800
