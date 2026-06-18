from fastapi import FastAPI
from contextlib import asynccontextmanager

from db.redis import set_redis_client, close_redis_client
from routers import alerts, sensors


@asynccontextmanager
async def lifespan(app: FastAPI):
    # start redis
    await set_redis_client()

    # this will stay here until the very end
    yield

    # close redis
    await close_redis_client()
    
app = FastAPI(lifespan=lifespan)


app.include_router(alerts.router)
app.include_router(sensors.router)

@app.get("/")
async def root():
    return {"message": "Hello World"}