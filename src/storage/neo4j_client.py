import logging
import os
from typing import List, Dict, Any

from neo4j import GraphDatabase

from src.storage.base import GraphStorage

logger = logging.getLogger(__name__)

class Neo4jClient(GraphStorage):

    def __init__(self):
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        self.driver = GraphDatabase.driver(uri, auth = (user, password))

    def close(self):
        self.driver.close()

    def insert_knowledge_triples(self, entities: list[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> bool:
        query = """
                UNWIND $entities AS entity
                MERGE (n:Entity {id: entity.id})
                SET n.type = entity.type, n.name = entity.name
                WITH n
                UNWIND $relationships AS rel
                MATCH (source:Entity {id: rel.source})
                MATCH (target:Entity {id: rel.target})
                CALL apoc.create.relationship(source, rel.relation, {}, target) YIELD rel AS r
                RETURN count(r) AS rel_count
                """
        try:
            with self.driver.session() as session:
                session.run(query, entities=entities, relationships=relationships)
                return True
        except Exception as e:
            logger.error(f"Neo4j Insertion Error: {str(e)}")
            return False

    def get_entity_context(self, entity_id: str, limit: int = 10) -> List[str]:
        query = """
                MATCH (source:Entity {id: $entity_id})-[rel]->(target:Entity)
                RETURN source.id AS src, type(rel) AS relationship, target.id AS tgt
                LIMIT $limit
                """
        with self.driver.session() as session:
            records = session.run(query, entity_id=entity_id, limit=limit)
            return [f"[{r['src']}] --({r['relationship']})--> [{r['tgt']}]" for r in records]





