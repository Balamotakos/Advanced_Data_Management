# api/db/postgres.py
import os
import asyncpg

#same idea as redis 

pg_pool = None

async def set_pg():
    global pg_pool

    host = os.getenv("POSTGRES_HOST", "localhost")
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD") 
    db = os.getenv("POSTGRES_DB", "billing_db")
    try:
        pg_pool = await asyncpg.create_pool(
            host=host,
            user=user,
            password=password,
            database=db,
            port=5432,
            min_size=1,
            max_size=10,
        )
        print("Connected to PostgreSQL")
    except Exception as e:
        print(f"Error connecting to PostgreSQL: {e}")
        raise e  
    


# I need async here because the pool is async
async def get_pg():
    global pg_pool
    #again should i put it or not ?
    # if pg_pool is None:
    #     raise Exception("PostgreSQL pool not initialized. Call set_pg() first.")
    # return pg_pool
    # the above doesnt work because the pool is not a connection, 
    # so i need to acquire a connection from the pool and return it.
    async with pg_pool.acquire() as conn:
        yield conn


async def close_pg():
    global pg_pool
    if pg_pool:
        await pg_pool.close()
        print("PostgreSQL connection closed")