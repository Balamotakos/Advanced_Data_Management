# api/routers/alerts.py
from fastapi import APIRouter, Depends
import json

from models.redis import FaultAlert
from db.redis import get_redis_client

# This groups all these endpoints under the /alerts URL
router = APIRouter(prefix="/alerts", tags=["Alerts"])

@router.post("/publish")
async def publish_alert(alert: FaultAlert, redis=Depends(get_redis_client)):    
    # Convert to a JSON string 
    alert_json = alert.model_dump_json()
    
    # Save it to a Redis List named 'active_alerts'
    await redis.lpush("active_alerts", alert_json)
    
    # Keep only the 100 most recent alerts 
    await redis.ltrim("active_alerts", 0, 99) 
    
    # Publish it to the Pub/Sub channel named fault_alerts_channel
    subs = await redis.publish("fault_alerts_channel", alert_json)
    
    return {"status": "success", "message": f"Alert published to {subs} subs and stored"}

@router.get("/active")
async def get_active_alerts(redis=Depends(get_redis_client)):    
    # get all items from the active_alerts list 
    raw_alerts = await redis.lrange("active_alerts", 0, -1)
    
    # Convert the JSON strings back into Python dictionaries to return to the user
    alerts = [json.loads(alert) for alert in raw_alerts]
    
    return {"active_alerts": alerts, "count": len(alerts)}
