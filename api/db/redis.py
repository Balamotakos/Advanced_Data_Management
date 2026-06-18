from redis import asyncio as redis
import os

#idea: 3 functions: set, get, close. The rest of the logic is handled by the api.

redis_client = None

async def set_redis_client():
    global redis_client
    host = os.getenv("REDIS_HOST", "localhost") #retrieve the host, fallback to localhost
    password = os.getenv("REDIS_PASSWORD")
    #creates a redis client and in the background it also creates the pool 
    #so i dont explicity need to create a pool, the client will handle it for me.
    #thats because im using asyncio 
    redis_client = redis.Redis(host=host, port=6379, password=password, decode_responses=True) 
    await redis_client.ping()  # Test the connection (in order to connect)
    print("Connected to Redis")

def get_redis_client():
    #im writing the code so it wont be called uninitialized
    # if redis_client is None:
    #     raise Exception("Redis client not initialized. Call set_redis_client() first.")
    return redis_client

async def close_redis_client():
    global redis_client
    if redis_client:
        await redis_client.close()
        # await redis_client.ping()  # why the documentation says to ping after closing ?
        print("Redis connection closed")