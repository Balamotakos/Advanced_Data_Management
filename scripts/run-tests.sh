echo "Starting k6 tests"

# python3 /scripts/cassandra-test.py > /results/cassandra_summury.txt

k6 run /scripts/neo4j-test.js > /results/neo4j_summary.txt

k6 run /scripts/redis-test.js > /results/redis_summary.txt

# python3 /scripts/postgres-test.py > /results/postgres_summury.txt

echo "Benchmarks complete! Results at the results folder."