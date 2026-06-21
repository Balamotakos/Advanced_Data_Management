# api/routers/sensors.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime, timezone
import asyncio
import json

from db.redis import get_redis_client
from db.cassandra import get_cassandra_session

from models.cassandra import SensorReadings, SensorBatch

# This groups all these endpoints under the /sensors URL
router = APIRouter(prefix="/sensors", tags=["Sensors readings"])

def helper_post_readings(batch: SensorBatch, cassandra_session):
    #used ? in order to have prepare and not execute 
    query = """
        INSERT INTO sensor_readings (sensor_id, reading_time, metric_type, value, unit, quality_flag)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    prepared = cassandra_session.prepare(query)

    for reading in batch.readings:
        # If reading_time is not provided, use the current time in UTC
        reading.reading_time = reading.reading_time or datetime.now(timezone.utc)

        cassandra_session.execute(prepared, (
            reading.sensor_id,
            reading.reading_time,
            reading.metric_type,
            reading.value,
            reading.unit,
            reading.quality_flag
        ))

def helper_get_readings(sensor_id: str, limit: int, from_time: datetime ,cassandra_session):
    if from_time:
        query = """
            SELECT * FROM sensor_readings 
            WHERE sensor_id = %s AND reading_time >= %s 
            ORDER BY reading_time DESC LIMIT %s
        """
        rows = cassandra_session.execute(query, (sensor_id, from_time, limit))
    else:
        query = """
            SELECT * FROM sensor_readings 
            WHERE sensor_id = %s
            ORDER BY reading_time DESC LIMIT %s
        """
        rows = cassandra_session.execute(query, (sensor_id, limit))

    return rows
@router.post("/readings")
async def ingest_sensor_readings(batch: SensorBatch, cassandra_session=Depends(get_cassandra_session)):
    try:
        await asyncio.to_thread(helper_post_readings, batch, cassandra_session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write to Cassandra: {e}")
    
    return {"status": "success", "message": f"Posted {len(batch.readings)} sensor readings"}

@router.get("/{sensor_id}/readings")
async def get_sensor_readings(sensor_id: str, 
                              limit: int = Query(50, gt=1, le=10000),
                              from_time: Optional[datetime] = None, 
                              cassandra_session=Depends(get_cassandra_session)):
    

    try:
        rows = await asyncio.to_thread(helper_get_readings, sensor_id, limit, from_time, cassandra_session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read from Cassandra: {e}")
    
    result = []
    for row in rows:
        result.append({
            "sensor_id": row.sensor_id,
            "reading_time": row.reading_time.isoformat(),
            "metric_type": row.metric_type,
            "value": row.value,
            "unit": row.unit,
            "quality_flag": row.quality_flag
        })

    return {"Status": "success", "sensor_id": sensor_id, "readings": result}




@router.get("/{sensor_id}/summary")
async def get_sensor_summary(sensor_id: str, redis=Depends(get_redis_client)):
    # Get the summary for the given sensor_id from Redis
    summary_json = await redis.get(f"sensor_summary:{sensor_id}")
    
    if summary_json is None:
        raise HTTPException(
            status_code=404, 
            detail=f"No summary found for sensor {sensor_id}"
        )
    
    # Convert the JSON string back into a Python dictionary
    summary = json.loads(summary_json)
    
    return {"sensor_id": sensor_id, "summary": summary}