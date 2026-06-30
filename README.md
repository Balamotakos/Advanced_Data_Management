# GridSense — Smart Power Grid Analytics Platform

GridSense is a polyglot persistence prototype for modern electrical distribution networks. It coordinates five storage technologies to meet strict SLAs for time-series ingestion, topological traversal, and financial consistency.

---

## Prerequisites

- **Docker** (latest)
- **Docker Compose** v2.0+
- A `.env` file in the project root (see below)

### `.env` Variables

| Variable | Description |
| :--- | :--- |
| `CASSANDRA_PASSWORD` | Cassandra cluster password |
| `NEO4J_USER` | Neo4j username (default: `neo4j`) |
| `NEO4J_PASSWORD` | Neo4j password |
| `MONGO_USER` | MongoDB root username |
| `MONGO_PASSWORD` | MongoDB root password |
| `POSTGRES_USER` | PostgreSQL username (default: `admin`) |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `REDIS_PASSWORD` | Redis password |

---

## Getting Started

### 1. Start the infrastructure

```bash
docker compose up --build 
```

Launches all databases, the API, and initialization containers. The API becomes healthy only after all databases are ready and schema initialization completes. It also populates the dbs via the seed container and run some perfomance test via the k6 and custom-scripts containers

### 2. Seed the data

```bash
docker compose run seed
```

Populates the system with:
- 50,000 sensor readings
- 300-node grid topology
- 30 equipment profiles
- 100 billing accounts

### 3. Verify the API

```bash
curl http://localhost:8000/
```

### 4. Benchmark Redis, neo4j

```bash
docker compose run k6
```

### 5. Benchmark Cassandra, Mongo vs Postgres

```bash
docker compose run custom-scripts
```
---

## Service Architecture

| Service | Technology | Purpose |
| :--- | :--- | :--- |
| `timeseries-db` | **Cassandra** | High-throughput ingestion of sensor telemetry (voltage, temperature, etc.) |
| `graph-db` | **Neo4j** | Grid topology modelling; fault propagation and downstream impact analysis |
| `catalog-db` | **MongoDB** | Flexible, heterogeneous equipment metadata storage (JSON) |
| `billing-db` | **PostgreSQL** | ACID-compliant consumer accounts and billing records |
| `cache` | **Redis** | High-speed caching of dashboard aggregates and real-time alerts |
| `api` | **FastAPI** | Central REST gateway coordinating the polyglot layer |

---

## API Reference

### Sensor Readings — Cassandra

Retrieve the latest readings for a specific sensor:

```bash
curl "http://localhost:8000/sensors/SENSOR_001/readings"
```

### Fault Propagation Analysis — Neo4j

Find all downstream assets impacted by a failure at a given node:

```bash
curl "http://localhost:8000/grid/fault-impact/NODE_000001?max_depth=6"
```

### Equipment Details — MongoDB

Fetch the full metadata profile for a specific asset:

```bash
curl "http://localhost:8000/equipment/SM_00001"
```

### Account Balance — PostgreSQL

Retrieve the current balance and tariff rules for a premise:

```bash
curl "http://localhost:8000/billing/account/PREM_001"
```