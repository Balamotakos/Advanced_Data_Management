# api/db/mongo.py
import os
from motor.motor_asyncio import AsyncIOMotorClient

#same idea as redis 

mongo_client = None
mongo_db = None

async def set_mongo_client():
    global mongo_client, mongo_db
    host = os.getenv("MONGO_HOST", "localhost")
    user = os.getenv("MONGO_USER", "root")
    password = os.getenv("MONGO_PASSWORD")
    db = os.getenv("MONGO_DB", "catalog_db")

    uri = f"mongodb://{user}:{password}@{host}:27017"


    try:
        mongo_client = AsyncIOMotorClient(uri)
        mongo_db = mongo_client[db]
        # Test the connection
        await mongo_client.admin.command('ping')
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        raise e
    print("Connected to MongoDB")
    return mongo_client


async def close_mongo_client():
    global mongo_client
    if mongo_client:
        await mongo_client.close()
        print("MongoDB connection closed")

def get_mongo_db():
    #not returning the client so routes can use the db directly
    return mongo_db