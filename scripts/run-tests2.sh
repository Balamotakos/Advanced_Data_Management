echo "Starting python tests"

python /app/scripts/cassandra-test.py > /results/cassandra_summury.txt

python /app/scripts/postgres-test.py > /results/postgres_summury.txt

echo "Benchmarks complete! Results at the results folder."