# GridSense - Smart Power Grid Analytics Platform

GridSense is a polyglot persistence prototype designed to handle the diverse data requirements of a modern electrical distribution network. It coordinates five different storage technologies to satisfy strict SLAs for time-series ingestion, topological traversal, and financial consistency.

## Environment Requirements

To run the platform, you need:
- **Docker** (latest version)
- **Docker Compose** (v2.0+)
- **A `.env` file** in the project root with the following variables:
  - `CASSANDRA_PASSWORD`: Password for the Cassandra cluster.
  - `NEO4J_PASSWORD`: Password for the Neo4j graph database.
  - `MONGO_USER` / `MONGO_PASSWORD`: Root credentials for MongoDB.
  - `POSTGRES_PASSWORD`: Password for the PostgreSQL billing database.
  - `REDIS_PASSWORD`: Password for the Redis cache.
  - `NEO4J_USER`: Username for Neo4j (default: `neo4j`).
  - `POSTGRES_USER`: Username for Postgres (default: `admin`).

## Startup Instructions

1. **Launch the Infrastructure:**
   ```bash
   docker compose up -d
   ```
   *This will start all databases, the API, and the initialization containers. The API will only become healthy once all databases are ready and the schema initialization tasks have completed.*

2. **Seed the Data:**
   ```bash
   docker compose run seed
   ```
   *This populates the system with 50k sensor readings, a 300-node grid topology, 30 equipment profiles, and 100 billing accounts.*

3. **Verify the API:**
   ```bash
   curl http://localhost:8000/
   ```

## Service Architecture

| Service | Technology | Purpose |
| :--- | :--- | :--- |
| `timeseries-db` | **Cassandra** | High-throughput ingestion of sensor telemetry (Voltage, Temp, etc.). |
| `graph-db` | **Neo4j** | Models grid topology; used for fault propagation and downstream analysis. |
| `catalog-db` | **MongoDB** | Stores flexible, heterogeneous equipment metadata (JSON). |
| `billing-db` | **PostgreSQL** | ACID-compliant storage for consumer accounts and billing records. |
| `cache` | **Redis** | High-speed caching of dashboard aggregates and real-time alerts. |
| `api` | **FastAPI** | The central REST gateway coordinating the polyglot layer. |

## Example API Calls

### 1. Fetch Sensor Readings (Cassandra)
Retrieve the latest readings for a specific sensor:
```bash
curl "http://localhost:8000/sensors/readings?sensor_id=SENSOR_001"
```

### 2. Fault Propagation Analysis (Neo4j)
Find all downstream assets impacted by a failure at a specific node:
```bash
curl "http://localhost:8000/grid/fault-impact/NODE_000001?max_depth=6"
```

### 3. Get Equipment Details (MongoDB)
Fetch the full metadata profile for a specific asset:
```bash
curl "http://localhost:8000/equipment/SM_00001"
```

### 4. Check Account Balance (PostgreSQL)
Retrieve the current balance and tariff rules for a premise:
```bash
curl "http://localhost:8000/billing/account/PREM_001"
```
