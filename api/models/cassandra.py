# api/models/cassandra.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class SensorReadings(BaseModel):
    sensor_id: str
    reading_time: Optional[datetime] = None
    metric_type: str
    value: float
    unit: str
    quality_flag: int  # 0=good, 1=suspect, 2=bad


class SensorBatch(BaseModel):
    readings: list[SensorReadings]