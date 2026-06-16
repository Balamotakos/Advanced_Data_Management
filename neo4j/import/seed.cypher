// neo4j/import/seed.cypher
// Constraint — run once at startup

CREATE CONSTRAINT substation_id IF NOT EXISTS
    FOR (s:Substation) REQUIRE s.substation_id IS UNIQUE;

CREATE CONSTRAINT transformer_id IF NOT EXISTS
    FOR (t:Transformer) REQUIRE t.asset_id IS UNIQUE;


// ── Nodes ────────────────────────────────────────────────────────
// Grid Supply Point (top of hierarchy)
CREATE (:GridSupplyPoint {
    gsp_id: "GSP_NORTH", name: "Northern Grid Supply Point",
    voltage_kV: 132, region: "North Metro"
});

// Substations
CREATE (:Substation {
    substation_id: "SS_001", name: "Volos Primary",
    voltage_kV: 11, lat: 39.358, lon: 22.938,
    commissioned_year: 1998
});

CREATE (:Substation {
    substation_id: "SS_002", name: "Velestino Primary",
    voltage_kV: 10, lat: 37.358, lon: 20.938,
    commissioned_year: 2002
});

// Distribution Transformers
CREATE (:Transformer {
    asset_id: "TX_001_A", rating_kVA: 400,
    manufacturer: "ABB", model: "ONAN-400",
    installed: date("2012-06-15"),
    last_inspection: date("2024-09-01")
});

CREATE (:Transformer {
    asset_id: "TX_001_B", rating_kVA: 400,
    manufacturer: "ABB", model: "ONAN-400",
    installed: date("2012-06-15"),
    last_inspection: date("2024-09-01")
});

CREATE (:Transformer {
    asset_id: "TX_002_A", rating_kVA: 400,
    manufacturer: "ABB", model: "ONAN-400",
    installed: date("2012-06-15"),
    last_inspection: date("2024-09-01")
});


// Smart Meters (a few representative ones)
CREATE (:SmartMeter { meter_id: "SM_00001", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00002", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00003", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00004", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00005", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00006", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00007", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00008", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00009", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00010", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00011", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00012", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00013", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });

CREATE (:SmartMeter { meter_id: "SM_00014", premise_id: "PREM_10001",
    tariff_class: "residential", phase: "single" });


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