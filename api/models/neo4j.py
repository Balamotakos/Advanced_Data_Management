# api/models/neo4j.py
from pydantic import BaseModel, Field
from typing import List


class AffectedNode(BaseModel):
    node_id: str
    node_type: str
    name: str
    depth: int 

class FaultImpactResponse(BaseModel):
    origin_id: str
    affected_nodes: List[AffectedNode]
    total_affected: int

class GridNode(BaseModel):
    node_id: str
    # Enforce labels so users don't invent random ones
    node_type: str = Field(..., description="'GridSupplyPoint', 'Substation', 'Transformer', 'SmartMeter'")
    name: str

class GridConnection(BaseModel):
    from_node_id: str
    to_node_id: str
    relationship_type: str = Field(default="FEEDS", description="'FEEDS', 'SUPPLIES', 'CONNECTS_TO'")