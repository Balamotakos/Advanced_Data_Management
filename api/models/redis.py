# api/models/alerts.py

from pydantic import BaseModel
from datetime import datetime

class FaultAlert(BaseModel):
    alert_id: str
    node_id: str
    severity: str 
    message: str
    timestamp: datetime = None