import os
import time
import random
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv

from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
from cassandra.concurrent import execute_concurrent_with_args

import psycopg2
import psycopg2.extras

from neo4j import GraphDatabase

from pymongo import MongoClient, UpdateOne

# Reliably load .env from the root directory
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

def get_cassandra_session():
    host = os.getenv("CASSANDRA_HOST", "localhost")
    user = os.getenv("CASSANDRA_USER", "cassandra")
    password = os.getenv("CASSANDRA_PASSWORD")
    keyspace = "gridsense"

    auth_provider = PlainTextAuthProvider(username=user, password=password)
    cluster = Cluster([host], port=9042, auth_provider=auth_provider)

    print(f"Connecting to Cassandra at '{host}'...")
    
    max_retries = 30
    for i in range(max_retries):
        try:
            session = cluster.connect(keyspace)
            print(f"Connected to keyspace '{keyspace}'")
            return session, cluster
        except Exception as e:
            if i < max_retries - 1:
                print(f"Keyspace '{keyspace}' not ready yet. Retrying in 5 seconds... ({i+1}/{max_retries})")
                time.sleep(5)
            else:
                raise e

def seed_cassandra():
    print("\nStarting Cassandra Seeding Process (50,000 Time-Series Readings)...")
    
    session, cluster = get_cassandra_session()
    
    query1 = """
        INSERT INTO sensor_readings (sensor_id, reading_time, metric_type, 
                                    value, unit, quality_flag)
        VALUES (?, ?, ?, ?, ?, ?)
    """

    query2 = """
        INSERT INTO sensor_readings_by_minute (sensor_id, minute, reading_time, 
                                        metric_type, value, unit, quality_flag)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """


    prepared1 = session.prepare(query1)
    prepared2 = session.prepare(query2)
    
    base_time = datetime(2026, 6, 1, 12, 0, 0)
    readings1 = []
    readings2 = []
    CASSANDRA_METRICS = [
        {"type": "voltage", "unit": "V", "min": 220.0, "max": 240.0},
        {"type": "current", "unit": "A", "min": 10.0, "max": 50.0},
        {"type": "power_factor", "unit": "ratio", "min": 0.85, "max": 1.0},
        {"type": "temperature", "unit": "C", "min": 20.0, "max": 80.0}
    ]
    
    for r_idx in range(50000):
        s_idx = random.randint(1, 21)
        sensor_id = f"SENSOR_{s_idx:03d}"
        
        # Advance time slightly for each reading to create a realistic timeline
        r_time = base_time + timedelta(seconds=(r_idx // 10))
        minute = r_time.replace(second=0, microsecond=0)
        
        # Pick a random metric profile
        metric = random.choice(CASSANDRA_METRICS)
        random_value = round(random.uniform(metric["min"], metric["max"]), 2)
        # 90% chance of 0 (Good), 8% of 1 (Suspect), 2% of 2 (Bad)
        quality_flag = random.choices([0, 1, 2], weights=[0.9, 0.08, 0.02])[0]

        # Append to both execution lists
        readings1.append((sensor_id, r_time, metric["type"], random_value, metric["unit"], quality_flag))
        readings2.append((sensor_id, minute, r_time, metric["type"], random_value, metric["unit"], quality_flag))

    print("Executing 50,000 bulk inserts.")
    results_1 = execute_concurrent_with_args(session, prepared1, readings1, concurrency=100)
    results_2 = execute_concurrent_with_args(session, prepared2, readings2, concurrency=100)
    
    failed_1 = [success for success, _ in results_1 if not success]
    failed_2 = [success for success, _ in results_2 if not success]
    if failed_1 or failed_2:
        print(f"Cassandra: {len(failed_1)} primary inserts failed, {len(failed_2)} secondary failed.")
    else:
        print(f"Cassandra: Successfully dual-written 50,000 rows in two tables!")
        
    cluster.shutdown()


def get_postgres_connection():
    host = os.getenv("POSTGRES_HOST", "localhost")
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    db = os.getenv("POSTGRES_DB", "billing_db")

    print(f"\nConnecting to PostgreSQL at '{host}'...")
    max_retries = 30
    for i in range(max_retries):
        try:
            conn = psycopg2.connect(host=host, user=user, password=password, dbname=db)
            print(f"Connected to PostgreSQL database '{db}'")
            return conn
        except psycopg2.OperationalError as e:
            if i < max_retries - 1:
                print(f"PostgreSQL not ready yet. Retrying in 5 seconds... ({i+1}/{max_retries})")
                time.sleep(5)
            else:
                raise e


def seed_postgres():
    print("\nStarting PostgreSQL Seeding Process (Accounts and Invoices)...")
    conn = get_postgres_connection()
    cur = conn.cursor()

    # Seed Accounts
    # IDEMPOTENCY: ON CONFLICT DO NOTHING ensures running this twice creates no duplicates
    accounts_query = """
        INSERT INTO accounts (premise_id, customer_name, current_balance, tariff_rules)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (premise_id) DO NOTHING;
    """
    
   
    accounts_data = []
    
    for i in range(1, 101):
        t_class = random.choice(["residential", "commercial", "industrial"])
        
        # Make the JSON fields for tariff class
        tariff = {
            "tariff_class": t_class,
            "base_charge": 15.0 if t_class == "residential" else 50.0,
            "tax_exempt": random.choice([True, False]) if t_class != "residential" else False
        }
        
        accounts_data.append((
            f"PREM_{i:03d}", 
            f"Customer {i}", 
            round(random.uniform(0.0, 500.0), 2),
            json.dumps(tariff)
        ))

    print("   Executing bulk inserts to 'accounts'...", flush=True)
    #using extras cause execute many serialises things and i want it to be fast
    psycopg2.extras.execute_batch(cur, accounts_query, accounts_data)

    # Seed Invoices
    # insert ONLY if the premise doesn't already have an invoice for this period
    invoices_query = """
        INSERT INTO invoices (premise_id, billing_period, total_amount)
        SELECT %s, %s, %s
        WHERE NOT EXISTS (
            SELECT 1 FROM invoices WHERE premise_id = %s AND billing_period = %s
        );
    """
    invoices_data = []
    for i in range(1, 101):
        premise = f"PREM_{i:03d}"
        period = "2026-06"
        amount = round(random.uniform(50.0, 300.0), 2)
        
        # 5 variables: 3 for the INSERT, and 2 for the WHERE NOT EXISTS check
        invoices_data.append((premise, period, amount, premise, period))
        
    print("   Executing bulk inserts to 'invoices'...", flush=True)
    psycopg2.extras.execute_batch(cur, invoices_query, invoices_data)

    # Commit changes to database
    conn.commit()
    cur.close()
    conn.close()
    print(f"PostgreSQL: Successfully seeded {len(accounts_data)} accounts and {len(invoices_data)} invoices!")


def get_mongo_connection():
    host = os.getenv("MONGO_HOST", "localhost")
    user = os.getenv("MONGO_USER")
    password = os.getenv("MONGO_PASSWORD")
    db = os.getenv("MONGO_DB", "catalog_db")
    uri = f"mongodb://{user}:{password}@{host}:27017"

    print(f"\nConnecting to Mongo at '{host}'...")
    try:
        client = MongoClient(uri)
        mongo_db = client[db]
        # Force the connection
        client.admin.command('ping')
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        raise e
    print("Connected to MongoDB")
    return client, mongo_db



def seed_mongo():
    print("\nStarting Mongo Seeding Process (30 equipment records)...")
    client, db = get_mongo_connection()
    collection = db["equipment"]
    
    operations = []
    
    for i in range(1, 21):
        equip_type = "SmartMeter"
        asset_id = f"SM_{i:05d}"
        specs = {
            "firmware_version": f"v{random.randint(1, 4)}.{random.randint(0, 9)}",
            "mac_address": f"00:1A:2B:3C:4D:{i:02X}",
            "connection_protocol": random.choice(["DLMS/COSEM", "Modbus", "Zigbee"]),
            "tariff_class": random.choice(["residential", "commercial", "industrial"]),
            "phase": random.choice(["single", "three"]),
            "premise_id": f"PREM_{i:03d}"
        }
        doc = {
            "asset_id": asset_id,
            "equipment_type": equip_type,
            "manufacturer": random.choice(["Siemens", "ABB", "GE", "Schneider Electric"]),
            "installation_date": f"202{random.randint(0, 6)}-0{random.randint(1, 9):02d}-15",
            "specifications": specs
        }

        operations.append(UpdateOne(
            {"asset_id": asset_id}, 
            {"$setOnInsert": doc}, 
            upsert=True
        ))


    for i in range(1, 8):
        equip_type = "Transformer"
        asset_id = f"TX_{i:03d}"
        specs = {
            "power_rating_kva": random.choice([400, 500, 1000, 2000]),
            "model": f"ONAN-{random.choice([400, 500, 1000])}",
            "cooling_type": random.choice(["ONAN", "ONAF", "OFAF"]),
            "oil_capacity_liters": random.randint(500, 2500),
            "last_inspection": f"2024-0{random.randint(1, 9):02d}-01"
        }
        doc = {
            "asset_id": asset_id,
            "equipment_type": equip_type,
            "manufacturer": random.choice(["Siemens", "ABB", "GE", "Schneider Electric"]),
            "installation_date": f"202{random.randint(0, 6)}-0{random.randint(1, 9):02d}-15",
            "specifications": specs
        }

        operations.append(UpdateOne(
            {"asset_id": asset_id}, 
            {"$setOnInsert": doc}, 
            upsert=True
        ))


    for i in range(1, 4):
        equip_type = "Substation"
        asset_id = f"SUB_{i:03d}"
        specs = {
            "area_code": f"ZONE_{random.randint(1, 5)}",
            "transmission_voltage_kv": random.choice([10, 11, 20]),
            "lat": round(random.uniform(37.0, 40.0), 4),
            "lon": round(random.uniform(20.0, 24.0), 4),
            "commissioned_year": random.randint(1995, 2015),
            "is_manned_facility": random.choice([True, False])
        }
        
        doc = {
            "asset_id": asset_id,
            "equipment_type": equip_type,
            "manufacturer": random.choice(["Siemens", "ABB", "GE", "Schneider Electric"]),
            "installation_date": f"202{random.randint(0, 6)}-0{random.randint(1, 9):02d}-15",
            "specifications": specs 
        }
        
        #Skip if Exists 
        operations.append(UpdateOne(
            {"asset_id": asset_id}, 
            {"$setOnInsert": doc}, 
            upsert=True
        ))
        
    print("   Executing bulk upserts to 'equipment'...", flush=True)
    result = collection.bulk_write(operations)
    
    print(f"MongoDB: Successfully seeded {result.upserted_count} equipment catalog items")
    client.close()


def get_neo4j_connection():
    host = os.getenv("NEO4J_HOST", "localhost")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD")
    uri = f"bolt://{host}:7687"

    print(f"\nConnecting to Neo4j at '{uri}'...")
    max_retries = 30
    for i in range(max_retries):
        try:
            driver = GraphDatabase.driver(uri, auth=(user, password))
            driver.verify_connectivity()
            print("Connected to Neo4j")
            return driver
        except Exception as e:
            if i < max_retries - 1:
                print(f"Neo4j not ready yet. Retrying in 5 seconds... ({i+1}/{max_retries})")
                time.sleep(5)
            else:
                raise e


def seed_neo4j():
    """
    Generates 10 Substations, 40 Transformers, and 200 Smart Meters.
    Connects them to the existing Grid Supply Point.
    """
    print("\nStarting Neo4j Seeding Process (10 Substations, 40 Transformers, 200 Meters)...")
    driver = get_neo4j_connection()
    
    with driver.session() as session:
        print("   Generating topology hierarchy...")
        
        # Loop strictly 10 times for 10 new Python-generated Substations
        for sub_i in range(1, 11): 
            sub_id = f"SS_PY_{sub_i:03d}"
            
            # MERGE Substation and link to the GSP created in seed.cypher
            session.run("""
                MATCH (g:GridSupplyPoint {gsp_id: 'GSP_NORTH'})
                MERGE (s:Substation {substation_id: $sub_id})
                ON CREATE SET 
                    s.node_id = $node_id, 
                    s.name = $name, 
                    s:GridNode
                MERGE (g)-[:FEEDS {feeder_id: $feeder_id, voltage_kV: 11}]->(s)
            """, 
            sub_id=sub_id, 
            node_id=f"PY_NODE_SUB_{sub_i:03d}", 
            name=f"Python Substation {sub_i}", 
            feeder_id=f"F_PY_{sub_i:03d}")
            
            # 4 Transformers per Substation (Total: 40)
            for tx_j in range(1, 5):
                tx_global_idx = (sub_i - 1) * 4 + tx_j
                tx_id = f"TX_PY_{tx_global_idx:03d}" 
                
                session.run("""
                    MATCH (s:Substation {substation_id: $sub_id})
                    MERGE (t:Transformer {asset_id: $tx_id})
                    ON CREATE SET 
                        t.node_id = $node_id, 
                        t.name = $name, 
                        t:GridNode
                    MERGE (s)-[:SUPPLIES {cable_id: $cable_id, distance_m: 250}]->(t)
                """, 
                sub_id=sub_id, 
                tx_id=tx_id, 
                node_id=f"PY_NODE_TX_{tx_global_idx:03d}", 
                name=f"Python Transformer {tx_global_idx}", 
                cable_id=f"CB_PY_{tx_global_idx:03d}")
                
                # 5 Smart Meters per Transformer (Total: 200)
                for sm_k in range(1, 6):
                    sm_global_idx = (tx_global_idx - 1) * 5 + sm_k
                    sm_id = f"SM_PY_{sm_global_idx:05d}"
                    
                    session.run("""
                        MATCH (t:Transformer {asset_id: $tx_id})
                        MERGE (m:SmartMeter {meter_id: $sm_id})
                        ON CREATE SET 
                            m.node_id = $node_id, 
                            m.name = $name, 
                            m:GridNode
                        MERGE (t)-[:CONNECTS_TO]->(m)
                    """, 
                    tx_id=tx_id, 
                    sm_id=sm_id, 
                    node_id=f"PY_NODE_SM_{sm_global_idx:05d}", 
                    name=f"Python Smart Meter {sm_global_idx}")
                    
    driver.close()
    print("Neo4j: Successfully generated the requested topology!")


print("Starting seeding the databases\n")
print("\nStarting Cassandra seeding\n")
cass_start = time.time()

seed_cassandra()
    
cass_end = round(time.time() - cass_start, 2)
print(f"\nCassandra Seeding Complete in {cass_end} seconds!")



print("\nStarting Postgres seeding\n")
post_start = time.time()

seed_postgres()
    
post_end = round(time.time() - post_start, 2)
print(f"\nPostgres Seeding Complete in {post_end} seconds!")


print("\nStarting Mongo seeding\n")
mongo_start = time.time()

seed_mongo()
    
mongo_end = round(time.time() - mongo_start, 2)
print(f"\nMongo Seeding Complete in {mongo_end} seconds!")



print("\nStarting Neo4j seeding\n")
neo4j_start = time.time()

seed_neo4j()

neo4j_end = round(time.time() - neo4j_start, 2)
print(f"\nNeo4j Seeding Complete in {neo4j_end} seconds!")

print("\n--- ALL SEEDING COMPLETED SUCCESSFULLY ---")