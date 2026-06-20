# api/models/mongo.py
from pydantic import BaseModel, ConfigDict

class Equipment(BaseModel):
    asset_id: str
    manufacturer: str
    equipment_type: str 

    model_config = ConfigDict(extra='allow')


class EquipmentUpdate(BaseModel):
    #cant update id
    manufacturer: str | None = None
    equipment_type: str | None = None

    model_config = ConfigDict(extra='allow')