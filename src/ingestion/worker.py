import json
import signal
import sys
import logging
from typing import Optional

from src.ingestion.webhook import StreamingEvent
from src.queue.base import EventQueue
from src.ingestion.base import EntityExtractor, EmbeddingGenerator
from src.storage.base import GraphStorage, VectorStorage

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("IngestionWorker")


class IngestionWorker:
    """
    Asynchronous event worker that pulls payloads from the queue,
    runs AI entity extraction and vector embedding generation,
    and writes dual data into Neo4j and Elasticsearch.
    """

    def __init__(
            self,
            queue: EventQueue,
            extractor: EntityExtractor,
            embedder: EmbeddingGenerator,
            graph_store: GraphStorage,
            vector_store: VectorStorage,
            queue_name: str = "incident_graph_events",
    ):
        self.queue = queue
        self.extractor = extractor
        self.embedder = embedder
        self.graph_store = graph_store
        self.vector_store = vector_store
        self.queue_name = queue_name
        self.is_running = True

        # Register graceful shutdown signals
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

    def _handle_shutdown(self, signum, frame):
        logger.info("Shutdown signal received. Finishing current cycle and stopping worker...")
        self.is_running = False

    def process_single_event(self, raw_payload: str) -> bool:
        """Deserializes, extracts, embeds, and stores a single streaming event."""
        try:
            # 1. Parse into Pydantic schema
            data = json.loads(raw_payload)
            event = StreamingEvent(**data)
            logger.info(f"Processing event: ID={event.event_id} | Source={event.source} | Author={event.author}")

            # 2. Concurrently/Sequentially run AI processing
            extraction = self.extractor.extract(event.content)
            vector = self.embedder.generate_embedding(event.content)

            # 3. Write Knowledge Graph Triples to Neo4j
            entities_dict = [e.model_dump() for e in extraction.entities]
            relationships_dict = [r.model_dump() for r in extraction.relationships]

            if entities_dict or relationships_dict:
                self.graph_store.insert_knowledge_triples(
                    entities=entities_dict,
                    relationships=relationships_dict
                )
                logger.info(f"Graph Store: Inserted {len(entities_dict)} nodes and {len(relationships_dict)} edges.")

            # 4. Write Dense Vector + Text to Elasticsearch
            formatted_text = f"[{event.source.upper()}] Author: {event.author} | Content: {event.content}"
            self.vector_store.insert_event(
                event_id=event.event_id,
                raw_text=formatted_text,
                vector=vector
            )
            logger.info(f"Vector Store: Indexed event {event.event_id} into Elasticsearch.")
            return True

        except Exception as e:
            logger.error(f"Failed to process event payload: {e}", exc_info=True)
            return False

    def run(self):
        """Main execution loop."""
        logger.info(f"Worker initialized. Listening to queue: '{self.queue_name}'...")

        while self.is_running:
            # Blocking pop with 2-second timeout to allow checking self.is_running flag
            payload: Optional[str] = self.queue.dequeue(self.queue_name, timeout=2)
            if payload:
                self.process_single_event(payload)

        logger.info("Worker gracefully stopped.")