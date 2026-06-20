from fastapi import FastAPI
from contextlib import asynccontextmanager

from db.redis import set_redis_client, close_redis_client
from db.postgres import set_pg, close_pg
from db.mongo import set_mongo_client, close_mongo_client
from routers import alerts, sensors, billing, equipment


@asynccontextmanager
async def lifespan(app: FastAPI):
    # start redis, postgres, mongo
    await set_redis_client()
    await set_pg()
    await set_mongo_client()

    # this will stay here until the very end
    yield

    # close redis, postgres, mongo
    await close_redis_client()
    await close_pg()
    await close_mongo_client()

app = FastAPI(lifespan=lifespan)


app.include_router(alerts.router)
app.include_router(sensors.router)
app.include_router(billing.router)  
app.include_router(equipment.router)


@app.get("/")
async def root():
    return {"message": "Hello World"}