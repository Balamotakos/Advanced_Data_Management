from fastapi import FastAPI
from contextlib import asynccontextmanager

from db.redis import set_redis_client, close_redis_client
from db.postgres import set_pg, close_pg
from routers import alerts, sensors, billing


@asynccontextmanager
async def lifespan(app: FastAPI):
    # start redis, postgres
    await set_redis_client()
    await set_pg()

    # this will stay here until the very end
    yield

    # close redis, postgres
    await close_redis_client()
    await close_pg()
    
app = FastAPI(lifespan=lifespan)


app.include_router(alerts.router)
app.include_router(sensors.router)
app.include_router(billing.router)  

@app.get("/")
async def root():
    return {"message": "Hello World"}