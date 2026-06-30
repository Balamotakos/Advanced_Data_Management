import os
import time
import json
from dotenv import load_dotenv
from pymongo import MongoClient
import psycopg2

env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

# ----------------------------------------------------------------------
# Database connections
# ----------------------------------------------------------------------
mongo_client = MongoClient(
    f"mongodb://{os.getenv('MONGO_USER')}:{os.getenv('MONGO_PASSWORD')}@"
    f"{os.getenv('MONGO_HOST', 'localhost')}:27017"
)
mongo_db = mongo_client["catalog_db"]
mongo_collection = mongo_db["equipment"]

pg_conn = psycopg2.connect(
    host=os.getenv("POSTGRES_HOST", "localhost"),
    user=os.getenv("POSTGRES_USER"),
    password=os.getenv("POSTGRES_PASSWORD"),
    dbname=os.getenv("POSTGRES_DB", "billing_db")
)
pg_cur = pg_conn.cursor()

def setup_postgres():
    # Create a temporary table (exists only for this connection, auto-dropped when closed)
    pg_cur.execute("""
        CREATE TEMP TABLE equipment (
            asset_id TEXT PRIMARY KEY,
            document JSONB
        )
    """)
    pg_conn.commit()
    # Copy the 30 MongoDB documents into PostgreSQL
    mongo_docs = list(mongo_collection.find({}, {"_id": 0}))
    for doc in mongo_docs:
        pg_cur.execute(
            "INSERT INTO equipment (asset_id, document) VALUES (%s, %s)",
            (doc["asset_id"], json.dumps(doc))
        )
    pg_conn.commit()
    print(f"Inserted {len(mongo_docs)} equipment records into PostgreSQL.\n")

# Benchmark a query (10 runs, returns mean time in ms)
def benchmark_query(label, func):
    times = []
    for _ in range(10):
        start = time.perf_counter()
        func()
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)
    mean_ms = sum(times) / len(times)
    print(f"{label:45} mean: {mean_ms:.3f} ms")
    return mean_ms

# MongoDB queries
def mongo_q1():
    return list(mongo_collection.find(
        {"specifications.firmware_version": {"$regex": "^3\\."}}
    ))

def mongo_q2():
    return list(mongo_collection.find(
        {"equipment_type": "SmartMeter",
         "specifications.rated_voltage": {"$gt": 230}}
    ))

def mongo_q3():
    return list(mongo_collection.aggregate([
        {"$group": {"_id": "$equipment_type", "count": {"$sum": 1}}}
    ]))

# PostgreSQL queries
def pg_q1():
    pg_cur.execute(
        "SELECT * FROM equipment "
        "WHERE document->'specifications'->>'firmware_version' LIKE '3.%'"
    )
    return pg_cur.fetchall()

def pg_q2():
    pg_cur.execute(
        "SELECT * FROM equipment "
        "WHERE document->>'equipment_type' = 'SmartMeter' "
        "AND (document->'specifications'->>'rated_voltage')::numeric > 230"
    )
    return pg_cur.fetchall()

def pg_q3():
    pg_cur.execute(
        "SELECT document->>'equipment_type' AS type, COUNT(*) "
        "FROM equipment "
        "GROUP BY document->>'equipment_type'"
    )
    return pg_cur.fetchall()

# ----------------------------------------------------------------------
# Run benchmarks
# ----------------------------------------------------------------------
if __name__ == "__main__":
    setup_postgres()

    print("=== MongoDB Queries ===")
    mongo_times = {
        "Q1_firmware": benchmark_query("Mongo Q1 (firmware starts with '3.')", mongo_q1),
        "Q2_voltage": benchmark_query("Mongo Q2 (SmartMeter, voltage>230)", mongo_q2),
        "Q3_group": benchmark_query("Mongo Q3 (count by type)", mongo_q3),
    }

    print("\n=== PostgreSQL JSONB Queries ===")
    pg_times = {
        "Q1_firmware": benchmark_query("Postgres Q1 (firmware LIKE '3.%')", pg_q1),
        "Q2_voltage": benchmark_query("Postgres Q2 (SmartMeter, voltage>230)", pg_q2),
        "Q3_group": benchmark_query("Postgres Q3 (count by type)", pg_q3),
    }

    # Print a Markdown table
    print("\n### Mean execution time (ms) over 10 runs\n")
    header = f"{'Query':<25} {'MongoDB (ms)':>14} {'PostgreSQL (ms)':>18}"
    separator = "-" * len(header)

    print(separator)
    print(header)
    print(separator)

    queries = [
        ("Q1 (Firmware)",       mongo_times["Q1_firmware"], pg_times["Q1_firmware"]),
        ("Q2 (Type + Voltage)", mongo_times["Q2_voltage"],  pg_times["Q2_voltage"]),
        ("Q3 (Count by Type)",  mongo_times["Q3_group"],    pg_times["Q3_group"]),
    ]

    for name, mongo_val, pg_val in queries:
        print(f"{name:<25} {mongo_val:>14.3f} {pg_val:>18.3f}")

    print(separator)

    pg_cur.close()
    pg_conn.close()
    mongo_client.close()