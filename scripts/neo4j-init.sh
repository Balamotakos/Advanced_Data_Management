#!/bin/bash
echo "Starting Neo4j database initialization..."

# Using the service name "graph-db" to avoid the illegal underscore in Java URIs
cypher-shell -a bolt://graph-db:7687 -u neo4j -p "${NEO4J_PASSWORD}" -f /import/seed.cypher

echo "Neo4j initialization complete!"