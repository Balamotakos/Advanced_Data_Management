# api/models/postgres.py
from pydantic import BaseModel
from typing import Dict, Any, Optional
from datetime import datetime

class Account(BaseModel):
    premise_id: str
    customer_name: str
    current_balance: float = 0.00
    tariff_rules: Dict[str, Any]  # This perfectly maps to PostgreSQL's JSONB

class Invoice(BaseModel):
    # invoice_id is Optional because the DB generates it (SERIAL)
    invoice_id: Optional[int] = None 
    premise_id: str
    billing_period: str  # e.g., '2026-06'
    total_amount: float
    # generated_at is Optional because the DB sets the CURRENT_TIMESTAMP
    generated_at: Optional[datetime] = None