# api/db/neo4j.py
import os
from neo4j import AsyncGraphDatabase

#same idea as redis 

driver = None

async def set_driver():
    global driver
    host = os.getenv("NEO4J_HOST", "localhost")
    # i make an exception here for neo4j 
    # it appears it needs to be neo4j fro username
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD")

    uri = f"bolt://{host}:7687"
    driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
    await driver.verify_connectivity()
    
    print("Connected to Neo4j")

async def close_driver():
    global driver
    if driver:
        await driver.close()
        print("Neo4j driver connection closed")

def get_driver():
    return driver