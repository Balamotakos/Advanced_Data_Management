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