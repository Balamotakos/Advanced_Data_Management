#api/routers/billing.py
from fastapi import APIRouter, Depends, HTTPException
import json

from db.postgres import get_pg
from models.postgres import Account, Invoice

router = APIRouter(prefix="/billing", tags=["Billing"])

@router.post("/invoice")
async def create_invoice(invoice: Invoice, conn=Depends(get_pg)):
    query1 = """
        SELECT premise_id FROM accounts WHERE premise_id = $1
    """

    account_check = await conn.fetchval(
        query1, 
        invoice.premise_id
    )
    if not account_check:
        raise HTTPException(
            status_code=400, 
            detail="Cannot create invoice for a non-existent account"
        )
    query2 = """
        INSERT INTO invoices (premise_id, billing_period, total_amount)
        VALUES ($1, $2, $3)
        RETURNING invoice_id, generated_at
    """
    try:
        result = await conn.fetchrow(
            query2, 
            invoice.premise_id, 
            invoice.billing_period, 
            invoice.total_amount
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error creating invoice: {e}"
        )
   
    return {
        "invoice_id": result["invoice_id"],
        "premise_id": invoice.premise_id,
        "billing_period": invoice.billing_period,
        "total_amount": invoice.total_amount,
        "generated_at": result["generated_at"]
    }

@router.get("/account/{premise_id}")
async def get_account(premise_id: str, conn=Depends(get_pg)):
    query = "SELECT * FROM accounts WHERE premise_id = $1"
    account_data = await conn.fetchrow(query, premise_id)
    if not account_data:
        raise HTTPException(
            status_code=404, 
            detail=f"Account with premise_id '{premise_id}' not found"
        )

    tariff_rules_raw = account_data["tariff_rules"]
    if isinstance(tariff_rules_raw, str):
        tariff_rules = json.loads(tariff_rules_raw)
    else:
        tariff_rules = tariff_rules_raw

    return Account(
        premise_id=account_data["premise_id"],
        customer_name=account_data["customer_name"],
        current_balance=account_data["current_balance"],
        tariff_rules=tariff_rules
    )