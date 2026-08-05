from typing import List
from pydantic import BaseModel, Field

class EntityNode(BaseModel):
    """Represents a node in the Neo4j Knowledge Graph."""
    id: str = Field(..., description="Unique identifier for the entity (e.g., 'auth-service', 'PR-1042', 'Sarah')")
    type: str = Field(..., description="Category of entity: e.g., 'Microservice', 'PullRequest', 'Developer', 'Issue'")
    name: str = Field(..., description="Human-readable name of the entity")

class RelationshipEdge(BaseModel):
    """Represents a directed edge between two nodes in the Knowledge Graph."""
    source: str = Field(..., description="Entity ID where the relationship begins")
    relation: str = Field(..., description="UPPERCASE relationship type: e.g., 'DEPENDS_ON', 'MERGED_BY', 'MODIFIED'")
    target: str = Field(..., description="Entity ID where the relationship ends")

class ExtractionResult(BaseModel):
    """The root schema returned by the LLM entity extractor."""
    entities: List[EntityNode] = Field(default_factory=list, description="List of all extracted entities")
    relationships: List[RelationshipEdge] = Field(default_factory=list, description="List of all extracted relationships")