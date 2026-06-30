#!/bin/bash
echo "Starting Neo4j database initialization..."

cypher-shell -a bolt://graph-db:7687 -u neo4j -p "${NEO4J_PASSWORD}" -f /import/seed.cypher

echo "Neo4j initialization complete!"