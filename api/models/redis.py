# api/models/redis.py

from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class FaultAlert(BaseModel):
    alert_id: str
    node_id: str
    severity: str 
    message: str
    timestamp: Optional[datetime] = None