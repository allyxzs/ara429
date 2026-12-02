from __future__ import annotations
import os

def persist_report(report: dict, uri: str | None = None, user: str | None = None, password: str | None = None) -> int:
    """Upsert repository, module and dependency relationships into Neo4j."""
    from neo4j import GraphDatabase
    uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = user or os.getenv("NEO4J_USER", "neo4j")
    password = password or os.getenv("NEO4J_PASSWORD")
    if not password: raise ValueError("Set NEO4J_PASSWORD to enable graph persistence")
    repo = report["repository"]
    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()
        with driver.session() as session:
            session.run("MERGE (r:Repository {fingerprint:$fingerprint}) SET r.name=$name, r.score=$score, r.updatedAt=datetime()", fingerprint=repo["fingerprint"], name=repo["name"], score=report["summary"]["architecture_score"])
            session.run("MATCH (r:Repository {fingerprint:$fingerprint}) UNWIND $modules AS m MERGE (x:Module {repo:$fingerprint, name:m.name}) SET x.risk=m.risk, x.lines=m.lines, x.status=m.status MERGE (r)-[:CONTAINS]->(x)", fingerprint=repo["fingerprint"], modules=report["modules"])
            session.run("MATCH (r:Repository {fingerprint:$fingerprint}) UNWIND $edges AS e MATCH (a:Module {repo:$fingerprint,name:e.source}) MATCH (b:Module {repo:$fingerprint,name:e.target}) MERGE (a)-[d:DEPENDS_ON]->(b) SET d.weight=e.weight", fingerprint=repo["fingerprint"], edges=report["edges"])
    return len(report["modules"])
