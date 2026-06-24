#!/usr/bin/env bash

# Wait for the port to open
until printf "" 2>>/dev/null >>/dev/tcp/timeseries-db/9042; do
    sleep 5;
    echo "Waiting for cassandra...";
done

# The port is open, but the Password system takes a few extra seconds to boot.
echo "Port is open. Giving Cassandra 15 seconds to load the Authenticator..."
sleep 15;

echo "Executing init.cql script..."
cqlsh timeseries-db -u cassandra -p "$CASSANDRA_PASSWORD" -f /init.cql

echo "Tables and keyspace created Successfully!"