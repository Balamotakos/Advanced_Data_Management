from fastapi import FastAPI
from contextlib import asynccontextmanager

from db.redis import set_redis_client, close_redis_client
from db.postgres import set_pg, close_pg
from db.mongo import set_mongo_client, close_mongo_client
from db.cassandra import set_cassandra_cluster, close_cassandra_cluster
from db.neo4j import set_driver, close_driver
from routers import alerts, sensors, billing, equipment, grid


@asynccontextmanager
async def lifespan(app: FastAPI):
    # start redis, postgres, mongo, cassandra, neo4j
    await set_redis_client()
    await set_pg()
    await set_mongo_client()
    await set_cassandra_cluster()
    await set_driver()

    # this will stay here until the very end
    yield

    # close redis, postgres, mongo, cassandra, neo4j
    await close_redis_client()
    await close_pg()
    await close_mongo_client()
    await close_cassandra_cluster()
    await close_driver()

app = FastAPI(lifespan=lifespan)


app.include_router(alerts.router)
app.include_router(sensors.router)
app.include_router(billing.router)  
app.include_router(equipment.router)
app.include_router(grid.router)


@app.get("/")
async def root():
    return {"message": "Hello World"}