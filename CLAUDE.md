# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
The project is a polyglot persistence system designed for advanced data management. It uses a variety of databases, each suited for a specific data model, coordinated by a FastAPI backend.

### Architecture
- **API Layer**: FastAPI application (`/api`) that exposes endpoints for grid management, sensors, billing, equipment, and alerts.
- **Data Layer (Polyglot Persistence)**:
    - **Cassandra**: Time-series data (sensors, etc.).
    - **Neo4j**: Graph data (grid topology, relationships).
    - **MongoDB**: Catalog data (equipment details, metadata).
    - **PostgreSQL**: Billing and transactional data.
    - **Redis**: Caching layer.
- **Orchestration**: Docker Compose is used to manage all database containers and the API service.

## Development Commands

### Infrastructure
- **Start all services**: `docker compose up -d`
- **Stop all services**: `docker compose down`
- **View logs**: `docker compose logs -f`

### Data Initialization
- **Seed databases**: `docker compose run seed` (runs `scripts/seed.py`)

### Testing & Benchmarking
- **Run k6 benchmarks (Neo4j, Redis)**: `docker compose run k6` (executes `scripts/run-tests.sh`)
- **Run Python benchmarks (Cassandra, Postgres)**: `docker compose run custom-scripts` (executes `scripts/run-tests2.sh`)
- **View results**: Check the `/results` directory for summary text files.

## Code Structure
- `api/`: Backend source code.
    - `api/main.py`: Application entry point and database lifespan management.
    - `api/db/`: Database connection clients and configurations.
    - `api/routers/`: API endpoint definitions.
    - `api/models/`: Data models.
- `scripts/`: Utility scripts for seeding and benchmarking.
- `neo4j/`, `mongo/`, `postgres/`, `cql/`: Database initialization files and import data.
- `results/`: Output directory for benchmark results.
