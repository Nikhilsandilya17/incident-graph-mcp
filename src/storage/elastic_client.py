import logging
import os
import time
from typing import List, Dict, Any

from elasticsearch import Elasticsearch

from src.storage.base import VectorStorage


class ElasticClient(VectorStorage):
    """Contract for the Vector & Lexical search engine."""

    def __init__(self):
        self.index_name = "incident_logs"
        self.es = Elasticsearch(os.getenv("ES_URI", "http://localhost:9200"))
        self._initialize_index()

    def insert_event(self, event_id: str, raw_text: str, vector: List[float]) -> None:
        doc = {
            "event_id": event_id,
            "raw_text": raw_text,
            "vector": vector,
            "timestamp": int(time.time()),
        }
        logging.info(f"Inserting event {event_id}")
        self.es.index(index = self.index_name, document = doc)

    def hybrid_search(self, query_text: str, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        search_query = {
            "query": {"match": {"raw_text": query_text}},
            "knn": {
                "field": "vector",
                "query_vector": query_vector,
                "k": top_k,
                "num_candidates": 50
            },
            "rank": {"rrf": {}},
            "_source": ["event_id", "raw_text", "timestamp"]
        }
        logging.debug("Hybrid search query: %s", search_query)
        response = self.es.search(index=self.index_name, body=search_query, size=top_k)
        return [hit["_source"] for hit in response["hits"]["hits"]]

    def _initialize_index(self):
        logging.info("Initializing Elasticsearch index")
        if self.es.indices.exists(index=self.index_name):
            logging.warning("Index already exists. Skipping creation.")
            return

        mapping = {
            "mappings": {
                "properties": {
                    "event_id": {"type": "keyword"},
                    "raw_text": {"type": "text"},
                    "vector": {
                        "type": "dense_vector",
                        "dims": 384,
                        "index": True,
                        "similarity": "cosine"
                    },
                    "timestamp": {"type": "date"}
                }
            }
        }
        self.es.indices.create(index=self.index_name, body=mapping)
        logging.info("Elasticsearch index created successfully")