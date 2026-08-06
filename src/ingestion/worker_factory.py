import os
from src.queue.redis_queue import RedisEventQueue
from src.ingestion.extractor import RuleBasedEntityExtractor, FastEmbedGenerator
from src.storage.neo4j_client import Neo4jClient
from src.storage.elastic_client import ElasticClient
from src.ingestion.worker import IngestionWorker

_worker_instance = None

def get_worker_instance() -> IngestionWorker:
    """
    Factory function that wires and returns an IngestionWorker instance.
    Prevents duplicating initialization logic across worker entrypoints.
    """
    global _worker_instance
    if _worker_instance is None:
        queue = RedisEventQueue(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", 6379))
        )
        extractor = RuleBasedEntityExtractor()
        embedder = FastEmbedGenerator()
        graph_store = Neo4jClient()
        vector_store = ElasticClient()

        _worker_instance = IngestionWorker(
            queue=queue,
            extractor=extractor,
            embedder=embedder,
            graph_store=graph_store,
            vector_store=vector_store
        )
    return _worker_instance