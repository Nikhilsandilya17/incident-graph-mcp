from abc import ABC, abstractmethod
from typing import List
from src.ingestion.schemas import ExtractionResult


class EntityExtractor(ABC):
    """Abstract contract for extracting Knowledge Graph triples from unstructured text."""

    @abstractmethod
    def extract(self, text: str) -> ExtractionResult:
        """Parses unstructured text and outputs structured entities and relationships."""
        pass


class EmbeddingGenerator(ABC):
    """Abstract contract for generating dense vector embeddings."""

    @abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        """Converts raw text into a 384-dimensional dense vector."""
        pass