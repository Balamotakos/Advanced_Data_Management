# api/db/cassandra.py
import os
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
import asyncio
import time
   
    
#same idea as redis 

cassandra_session = None
cassandra_cluster = None


def helper():
    host = os.getenv("CASSANDRA_HOST", "localhost")
    user = os.getenv("CASSANDRA_USER")
    password = os.getenv("CASSANDRA_PASSWORD")

    keyspace = "gridsense"

    auth_provider = PlainTextAuthProvider(username=user, password=password)
    cassandra_cluster = Cluster([host], port=9042 ,auth_provider=auth_provider)

    # Added a retry loop to handle slow Cassandra startups
    max_retries = 5
    for i in range(max_retries):
        try:
            cassandra_session = cassandra_cluster.connect(keyspace)
            return cassandra_session, cassandra_cluster
        except Exception as e:
            if i < max_retries - 1:
                print(f" Keyspace '{keyspace}' not ready yet. Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise e
    # cassandra_session = cassandra_cluster.connect(keyspace)
    
    # return cassandra_session, cassandra_cluster

async def set_cassandra_cluster():
    global cassandra_session, cassandra_cluster

    # couldnt run with await so i need to run it in a thread, since cassandra driver is blocking
    cassandra_session, cassandra_cluster = await asyncio.to_thread(helper)
    
    print("Connected to Cassandra")


async def close_cassandra_cluster():
    global cassandra_cluster
    if cassandra_cluster:
        cassandra_cluster.shutdown()
        print("Cassandra cluster connection closed")

def get_cassandra_session():
    return cassandra_session
