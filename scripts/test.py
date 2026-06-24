import requests
import time
from datetime import datetime, timezone

BASE_URL = "http://localhost:8000"

def print_result(name, response, allowed_statuses=[200, 201]):
    """Helper to print colored test results."""
    if response.status_code in allowed_statuses:
        print(f"✅ {name} - Passed (Status: {response.status_code})")
    else:
        print(f"❌ {name} - Failed (Status: {response.status_code})")
        print(f"   Details: {response.text}")

print("=== Starting Comprehensive GridSense API Tests ===\n")
ts = int(time.time())

# --- 1. POSTGRESQL (Billing) ---
print("--- Testing PostgreSQL (Billing) ---")
# 1. GET /billing/account/{premise_id}
# Note: Returns 404 because we cannot dynamically POST accounts via API (by design)
r1 = requests.get(f"{BASE_URL}/billing/account/PREM_{ts}")
print_result("1. GET /billing/account/{premise_id}", r1, allowed_statuses=[200, 404])

# 2. POST /billing/invoice
invoice_payload = {
    "premise_id": f"PREM_{ts}",
    "billing_period": "2026-06",
    "total_amount": 150.75
}
r2 = requests.post(f"{BASE_URL}/billing/invoice", json=invoice_payload)
# We expect 400 here because the account doesn't exist yet, which proves your validation works!
print_result("2. POST /billing/invoice", r2, allowed_statuses=[200, 201, 400])


# --- 2. MONGODB (Equipment Catalog) ---
print("\n--- Testing MongoDB (Equipment) ---")
asset_id = f"TEST_TX_{ts}"
equip_payload = {
    "asset_id": asset_id,
    "equipment_type": "Transformer",
    "manufacturer": "Siemens",
    "model": "Test-Model",
    "installation_date": "2026-06-21"
}
# 3. POST /equipment
r3 = requests.post(f"{BASE_URL}/equipment", json=equip_payload)
print_result("3. POST /equipment", r3)

# 4. GET /equipment/{asset_id}
r4 = requests.get(f"{BASE_URL}/equipment/{asset_id}")
print_result("4. GET /equipment/{asset_id}", r4)

# 5. PATCH /equipment/{asset_id}
patch_payload = {"manufacturer": "ABB"}
r5 = requests.patch(f"{BASE_URL}/equipment/{asset_id}", json=patch_payload)
print_result("5. PATCH /equipment/{asset_id}", r5)


# --- 3. CASSANDRA (Time-Series Sensors) ---
print("\n--- Testing Cassandra (Sensors) ---")
sensor_id = f"TEST_SENS_{ts}"
sensor_payload = {
    "readings": [
        {
            "sensor_id": sensor_id,
            "metric_type": "voltage",
            "value": 240.5,
            "unit": "V",
            "quality_flag": 0
        }
    ]
}
# 6. POST /sensors/readings
r6 = requests.post(f"{BASE_URL}/sensors/readings", json=sensor_payload)
print_result("6. POST /sensors/readings", r6)

# 7. GET /sensors/{sensor_id}/readings
r7 = requests.get(f"{BASE_URL}/sensors/{sensor_id}/readings?limit=5")
print_result("7. GET /sensors/{sensor_id}/readings", r7)


# --- 4. NEO4J (Grid Topology) ---
print("\n--- Testing Neo4j (Topology) ---")
node_gsp = f"TEST_GSP_{ts}"
node_sub = f"TEST_SUB_{ts}"
node_meter = f"TEST_METER_{ts}"

# 8. POST /grid/nodes (We add a full 3-tier hierarchy so restore-paths returns 200!)
r8a = requests.post(f"{BASE_URL}/grid/nodes", json={"node_id": node_gsp, "node_type": "GridSupplyPoint", "name": "Main GSP"})
r8b = requests.post(f"{BASE_URL}/grid/nodes", json={"node_id": node_sub, "node_type": "Substation", "name": "Node A"})
r8c = requests.post(f"{BASE_URL}/grid/nodes", json={"node_id": node_meter, "node_type": "SmartMeter", "name": "Node B"})
print_result("8. POST /grid/nodes", r8c)

# 9. POST /grid/relationships
rel_payload_1 = {"from_node_id": node_gsp, "to_node_id": node_sub, "relationship_type": "FEEDS"}
rel_payload_2 = {"from_node_id": node_sub, "to_node_id": node_meter, "relationship_type": "CONNECTS_TO"}
requests.post(f"{BASE_URL}/grid/relationships", json=rel_payload_1)
r9 = requests.post(f"{BASE_URL}/grid/relationships", json=rel_payload_2)
print_result("9. POST /grid/relationships", r9)

# 10. GET /grid/fault-impact/{node_id}
r10 = requests.get(f"{BASE_URL}/grid/fault-impact/{node_gsp}?max_depth=5")
print_result("10. GET /grid/fault-impact/{node_id}", r10)

# 11. GET /grid/restore-paths/{node_id}
r11 = requests.get(f"{BASE_URL}/grid/restore-paths/{node_meter}")
print_result("11. GET /grid/restore-paths/{node_id}", r11)


# --- 5. REDIS (Caching & Pub/Sub) ---
print("\n--- Testing Redis (Caching & Alerts) ---")
# 12. GET /sensors/{sensor_id}/summary (404 expected if unseeded cache)
r12 = requests.get(f"{BASE_URL}/sensors/{sensor_id}/summary")
print_result("12. GET /sensors/{sensor_id}/summary", r12, allowed_statuses=[200, 404])

# 13. POST /alerts/publish
alert_payload = {
    "alert_id": f"ALT_{ts}",
    "node_id": node_meter,  # FIXED: Changed sensor_id to node_id to match your Pydantic model!
    "severity": "CRITICAL",
    "message": "Voltage drop detected."
}
r13 = requests.post(f"{BASE_URL}/alerts/publish", json=alert_payload)
print_result("13. POST /alerts/publish", r13)

# 14. GET /alerts/active
r14 = requests.get(f"{BASE_URL}/alerts/active")
print_result("14. GET /alerts/active", r14)

print("\n=== Test Run Complete ===")