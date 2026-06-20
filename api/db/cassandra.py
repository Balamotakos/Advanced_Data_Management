# api/db/cassandra.py
import os
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
import asyncio

#same idea as redis 

cassandra_session = None
cassnandra_cluster = None

async def set_cassandra_client():
    global cassandra_session, cassnandra_cluster
    host = os.getenv("CASSANDRA_HOST", "localhost")
    user = os.getenv("CASSANDRA_USER")
    password = os.getenv("CASSANDRA_PASSWORD")

    keyspace = "gridsense"
    
    auth_provider = PlainTextAuthProvider(username=user, password=password)
    
    cassnandra_cluster = Cluster([host], port=9042 ,auth_provider=auth_provider)
    
    cassandra_session = cassnandra_cluster.connect(keyspace)
    
    print("Connected to Cassandra")
