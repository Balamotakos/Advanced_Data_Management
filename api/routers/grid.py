# api/routers/grid.py (excerpt)

from fastapi import APIRouter, HTTPException, Depends
from db.neo4j import get_driver
from models.neo4j import AffectedNode, FaultImpactResponse, GridNode, GridConnection

router = APIRouter(prefix="/grid", tags=["Grid Topology"])

async def _node_exists(driver, node_id: str) -> bool:
    cypher = "MATCH (n {node_id: $node_id}) RETURN count(n) > 0 AS count"
    async with driver.session(database="neo4j") as session:
        result = await session.run(cypher, node_id=node_id)
        record = await result.single()
        return record["count"]


@router.get("/fault-impact/{node_id}", response_model=FaultImpactResponse)
async def get_fault_impact(node_id: str, max_depth: int = 6):
    """
    Return all nodes that would lose supply if node_id trips.
    Uses variable-length Cypher traversal — depth is bounded to prevent
    accidental full-graph scans on malformed input.
    """
    if max_depth > 10:
        raise HTTPException(status_code=400,
            detail="max_depth cannot exceed 10 to protect query performance")
    cypher = f"""
        MATCH (origin {{node_id: $node_id}})
        MATCH (origin)-[:FEEDS|SUPPLIES|CONNECTS_TO*1..{max_depth}]->(downstream)
        RETURN labels(downstream)[0] AS node_type,
        downstream.node_id AS node_id,
        downstream.name
        AS name,
        length(
        shortestPath((origin)-[:FEEDS|SUPPLIES|CONNECTS_TO*]-(downstream))
        ) AS depth
        ORDER BY depth
    """

    driver = get_driver()
    async with driver.session(database="neo4j") as session:
        result = await session.run(cypher,
            node_id=node_id, depth=max_depth)
        records = await result.data()
    if not records and not await _node_exists(driver, node_id):
        raise HTTPException(status_code=404,
            detail=f"Node '{node_id}' not found in topology graph")
    affected = [AffectedNode(**r) for r in records]
    return FaultImpactResponse(
        origin_id=node_id,
        affected_nodes=affected,
        total_affected=len(affected)
    )

@router.post("/nodes")
async def add_grid_node(node: GridNode, driver=Depends(get_driver)):
    #node type is a label and a dynamic one so i need apoc ... 
    cypher = """
        CALL apoc.create.node([$node_type], {node_id: $node_id, name: $name}) YIELD node
        RETURN node
    """
    async with driver.session(database="neo4j") as session:
        result = await session.run(cypher, **node.model_dump())
        record = await result.single()
        
    if not record:
        raise HTTPException(status_code=500, detail="Failed to create node")

    return {"status": "success", "node": record["node"]}

@router.post("/relationships")
async def add_grid_connection(connection: GridConnection, driver=Depends(get_driver)):
    if not await _node_exists(driver, connection.from_node_id) or not await _node_exists(driver, connection.to_node_id):
        raise HTTPException(status_code=404, detail="One or both nodes not found in topology graph")
    
    cypher = """
        MATCH (from {node_id: $from_node_id}), (to {node_id: $to_node_id})
        CALL apoc.create.relationship(from, $relationship_type, {}, to)
        YIELD rel
        RETURN rel
    """
    async with driver.session(database="neo4j") as session:
        result = await session.run(cypher, **connection.model_dump())
        record = await result.single()      

    if not record:
        raise HTTPException(status_code=500, detail="Failed to create relationship")
    
    return {"status": "success", "relationship": record["rel"]}


@router.get("/restore-paths/{node_id}")
async def get_alt_paths (node_id: str, driver=Depends(get_driver)):
    """
    Return alternative paths to the given node_id in case of a fault.
    This is a placeholder implementation and should be replaced with actual logic.
    """
    cypher = """
        MATCH (gsp:GridSupplyPoint)
        MATCH (target {node_id: $node_id})
        MATCH path = allShortestPaths((gsp)-[:FEEDS|SUPPLIES|CONNECTS_TO*1..10]-(target))
        RETURN 
            gsp.gsp_id AS source_supply,
            [n in nodes(path) | n.node_id] AS flow_path,
            length(path) AS total_hops
        ORDER BY total_hops ASC
    """
    async with driver.session(database="neo4j") as session:
        result = await session.run(cypher, node_id=node_id)
        records = await result.data()
    
    if not records:
        raise HTTPException(status_code=404, detail=f"No alternative paths found for node '{node_id}'")
    
    return {"status": "success", "alternative_paths": records}