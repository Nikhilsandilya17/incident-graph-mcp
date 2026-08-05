from abc import ABC, abstractmethod
from typing import Dict, List, Any


class GraphStorage(ABC):
    """Contract for the Knowledge Graph storage engine"""

    @abstractmethod
    def insert_knowledge_triples(self, entities: list[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> bool:
        """Insert nodes and edges into knowledge graph"""
        pass

    @abstractmethod
    def get_entity_context(self, entity_id: str, limit: int=10) -> List[str]:
        """Traverses the graph to find blast-radius dependencies."""
        pass

class VectorStorage(ABC):
    """Contract for the Vector & Lexical search engine."""

    @abstractmethod
    def insert_event(self, event_id: str, raw_text: str, vector: List[float]) -> None:
        """Indexes raw text alongside its dense vector embedding."""
        pass

    @abstractmethod
    def hybrid_search(self, query_text: str, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """Executes a combined semantic and hybrid search."""
        pass

