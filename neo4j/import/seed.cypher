// neo4j/import/seed.cypher
// Constraint — run once at startup
CREATE CONSTRAINT node_id_unique IF NOT EXISTS
    FOR (n:GridNode) REQUIRE n.node_id IS UNIQUE;

CREATE CONSTRAINT grid_supply_id IF NOT EXISTS
    FOR (g:GridSupplyPoint) REQUIRE g.gsp_id IS UNIQUE;

CREATE CONSTRAINT substation_id IF NOT EXISTS
    FOR (s:Substation) REQUIRE s.substation_id IS UNIQUE;

CREATE CONSTRAINT transformer_id IF NOT EXISTS
    FOR (t:Transformer) REQUIRE t.asset_id IS UNIQUE;

CREATE CONSTRAINT meter_id IF NOT EXISTS
    FOR (m:SmartMeter) REQUIRE m.meter_id IS UNIQUE;


// ── Nodes ────────────────────────────────────────────────────────
// Grid Supply Point (top of hierarchy)
CREATE (:GridNode:GridSupplyPoint {
    node_id: "NODE_000001", gsp_id: "GSP_NORTH", name: "Northern Grid Supply Point"
});

// Substations
CREATE (:GridNode:Substation {
    node_id: "NODE_000002", substation_id: "SS_001", name: "Volos Primary"
});

CREATE (:GridNode:Substation {
    node_id: "NODE_000003", substation_id: "SS_002", name: "Velestino Primary"
});

// Distribution Transformers
CREATE (:GridNode:Transformer {
    node_id: "NODE_000004", asset_id: "TX_001_A", name: "Optimus Prime" 
});

CREATE (:GridNode:Transformer {
    node_id: "NODE_000005", asset_id: "TX_001_B", name: "Bumblebee" 
});

CREATE (:GridNode:Transformer {
    node_id: "NODE_000006", asset_id: "TX_002_A", name: "Arcee" 
});


// Smart Meters (a few representative ones)
CREATE (:GridNode:SmartMeter { node_id: "NODE_000007",  meter_id: "SM_00001", name: "Voltmeter 1"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000008",  meter_id: "SM_00002", name: "Voltmeter 2"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000009",  meter_id: "SM_00003", name: "Voltmeter 3"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000010",  meter_id: "SM_00004", name: "Voltmeter 4"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000011",  meter_id: "SM_00005", name: "Voltmeter 5"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000012",  meter_id: "SM_00006", name: "Voltmeter 6"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000013",  meter_id: "SM_00007", name: "Voltmeter 7"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000014",  meter_id: "SM_00008", name: "ammeter 1"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000015",  meter_id: "SM_00009", name: "ammeter 2"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000016",  meter_id: "SM_00010", name: "ammeter 3"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000017",  meter_id: "SM_00011", name: "thermometer 1"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000018",  meter_id: "SM_00012", name: "thermometer 2"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000019",  meter_id: "SM_00013", name: "thermometer 3"});

CREATE (:GridNode:SmartMeter { node_id: "NODE_000020",  meter_id: "SM_00014", name: "thermometer 4"});


// ── Relationships ────────────────────────────────────────────────
// MATCH before MERGE to avoid duplicates in production scripts
// so why create ??
// MATCH (g:GridSupplyPoint {gsp_id:"GSP_NORTH"})
// MATCH (s:Substation {substation_id:"SS_001"})
// CREATE (g)-[:FEEDS {feeder_id:"F_001", voltage_kV:11, length_km:2.4}]->(s);
// MATCH (s:Substation {substation_id:"SS_001"})
// MATCH (t:Transformer {asset_id:"TX_001_A"})
// CREATE (s)-[:SUPPLIES {cable_id:"CB_001", distance_m:320}]->(t);
// MATCH (t:Transformer {asset_id:"TX_001_A"})
// MATCH (m:SmartMeter {meter_id:"SM_00001"})
// CREATE (t)-[:CONNECTS_TO]->(m);

// Connect GSP to both Substations
MATCH (g:GridSupplyPoint {gsp_id:"GSP_NORTH"})
MATCH (s1:Substation {substation_id:"SS_001"})
MATCH (s2:Substation {substation_id:"SS_002"})
MERGE (g)-[:FEEDS {feeder_id:"F_001", voltage_kV:11, length_km:2.4}]->(s1)
MERGE (g)-[:FEEDS {feeder_id:"F_002", voltage_kV:10, length_km:3.1}]->(s2);

// Connect Substations to Transformers
MATCH (s1:Substation {substation_id:"SS_001"})
MATCH (s2:Substation {substation_id:"SS_002"})
MATCH (t1a:Transformer {asset_id:"TX_001_A"})
MATCH (t1b:Transformer {asset_id:"TX_001_B"})
MATCH (t2a:Transformer {asset_id:"TX_002_A"})
MERGE (s1)-[:SUPPLIES {cable_id:"CB_001", distance_m:320}]->(t1a)
MERGE (s1)-[:SUPPLIES {cable_id:"CB_002", distance_m:150}]->(t1b)
MERGE (s2)-[:SUPPLIES {cable_id:"CB_003", distance_m:400}]->(t2a);

// Connect a batch of meters to TX_001_A
MATCH (t:Transformer {asset_id:"TX_001_A"})
MATCH (m:SmartMeter) WHERE m.meter_id IN ["SM_00001", "SM_00002", "SM_00003", "SM_00004", "SM_00005"]
MERGE (t)-[:CONNECTS_TO]->(m);

// Connect a batch of meters to TX_001_B
MATCH (t:Transformer {asset_id:"TX_001_B"})
MATCH (m:SmartMeter) WHERE m.meter_id IN ["SM_00006", "SM_00007", "SM_00008", "SM_00009", "SM_00010"]
MERGE (t)-[:CONNECTS_TO]->(m);

// Connect the remaining meters to TX_002_A
MATCH (t:Transformer {asset_id:"TX_002_A"})
MATCH (m:SmartMeter) WHERE m.meter_id IN ["SM_00011", "SM_00012", "SM_00013", "SM_00014"]
MERGE (t)-[:CONNECTS_TO]->(m);


// ── Sample traversal queries (test these work) ───────────────────
// Find all nodes downstream of a substation (up to depth 4)
// MATCH (s:Substation {substation_id:'SS_001'})-[:FEEDS|SUPPLIES|CONNECTS_TO*1..4]->(n)
// RETURN labels(n), n LIMIT 50;
// Find meters sharing a transformer with a given meter
// MATCH (:SmartMeter {meter_id:'SM_00001'})<-[:CONNECTS_TO]-(t:Transformer)-[:CONNECTS_TO]->(peer)
// RETURN peer.meter_id, peer.premise_id;