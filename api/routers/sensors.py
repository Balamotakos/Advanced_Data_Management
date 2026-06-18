# api/routers/sensors.py
from fastapi import APIRouter, Depends
import json

from db.redis import get_redis_client

# This groups all these endpoints under the /sensors URL
router = APIRouter(prefix="/sensors", tags=["Sensors readings"])



@router.get("/{sensor_id}/summary")
async def get_sensor_summary(sensor_id: str, redis=Depends(get_redis_client)):
    # Get the summary for the given sensor_id from Redis
    summary_json = await redis.get(f"sensor_summary:{sensor_id}")
    
    if summary_json is None:
        return {"status": "error", "message": f"No summary found for sensor {sensor_id}"}
    
    # Convert the JSON string back into a Python dictionary
    summary = json.loads(summary_json)
    
    return {"sensor_id": sensor_id, "summary": summary}