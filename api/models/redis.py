# api/models/redis.py

from pydantic import BaseModel, Optional
from datetime import datetime

class FaultAlert(BaseModel):
    alert_id: str
    node_id: str
    severity: str 
    message: str
    timestamp: Optional[datetime] = None