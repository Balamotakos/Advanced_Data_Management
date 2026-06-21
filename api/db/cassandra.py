# api/db/cassandra.py
import os
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
import asyncio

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
    cassandra_session = cassnandra_cluster.connect(keyspace)
    
    return cassandra_session, cassnandra_cluster

async def set_cassandra_cluster():
    global cassandra_session, cassnandra_cluster

    # couldnt run with await so i need to run it in a thread, since cassandra driver is blocking
    cassandra_session, cassandra_cluster = await asyncio.to_thread(helper)
    
    print("Connected to Cassandra")


async def close_cassandra_cluster():
    global cassandra_cluster
    if cassnandra_cluster:
        cassnandra_cluster.shutdown()
        print("Cassandra cluster connection closed")

def get_cassandra_session():
    return cassandra_session
