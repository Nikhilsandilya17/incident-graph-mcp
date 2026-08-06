import os
import logging
from typing import List, Dict, Any
from fastmcp import FastMCP

from src.storage.neo4j_client import Neo4jClient
from src.storage.elastic_client import ElasticClient
from src.ingestion.extractor import FastEmbedGenerator
from src.storage.base import GraphStorage, VectorStorage
from src.ingestion.base import EmbeddingGenerator
from src.telemetry.tracer import trace_mcp_tool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SentinelMCPServer")

# 1. Initialize FastMCP instance
mcp = FastMCP("Sentinel SRE Knowledge Platform")

# 2. Instantiate persistent clients (Dependency Inversion via Interface compliance)
graph_store: GraphStorage = Neo4jClient()
vector_store: VectorStorage = ElasticClient()
embedder: EmbeddingGenerator = FastEmbedGenerator()


@mcp.tool()
@trace_mcp_tool(tool_name="get_entity_blast_radius")
def get_entity_blast_radius(entity_id: str, limit: int = 10) -> str:
    """
    Traverses the Neo4j Knowledge Graph to retrieve upstream and downstream
    dependencies for a given service, PR, developer, or incident ID.

    Args:
        entity_id: The target entity (e.g., 'auth-service', 'payment-service', 'PR-101', 'sarah_dev')
        limit: Max number of relationship paths to return (default 10)

    Returns:
        A human-readable summary of graph connections and blast radius relationships.
    """
    try:
        relationships = graph_store.get_entity_context(entity_id=entity_id, limit=limit)

        if not relationships:
            return f"No graph dependencies found for entity: '{entity_id}'."

        output = [f"=== Blast Radius & Knowledge Graph Context for '{entity_id}' ==="]
        output.extend(relationships)
        return "\n".join(output)

    except Exception as e:
        logger.error(f"Error executing get_entity_blast_radius: {e}")
        return f"Error querying Knowledge Graph for entity '{entity_id}': {str(e)}"


@mcp.tool()
@trace_mcp_tool(tool_name="search_incident_logs")
def search_incident_logs(query: str, top_k: int = 5) -> str:
    """
    Executes a hybrid search (BM25 keyword search + 384-dim HNSW vector search)
    over Elasticsearch incident logs, PR messages, Slack threads, and PagerDuty alerts.

    Args:
        query: The natural language search query (e.g., 'JWT validation failure in payment service')
        top_k: Number of relevant incident entries to return (default 5)

    Returns:
        Relevant structured incident context sorted by Reciprocal Rank Fusion (RRF).
    """
    try:
        # Generate dense vector embedding for the search query
        query_vector = embedder.generate_embedding(query)

        # Run hybrid search in Elasticsearch
        results: List[Dict[str, Any]] = vector_store.hybrid_search(
            query_text=query,
            query_vector=query_vector,
            top_k=top_k
        )

        if not results:
            return f"No incident logs matched the query: '{query}'."

        output = [f"=== Hybrid Incident Search Results for '{query}' ==="]
        for idx, hit in enumerate(results, 1):
            event_id = hit.get("event_id", "N/A")
            raw_text = hit.get("raw_text", "")
            timestamp = hit.get("timestamp", "N/A")
            output.append(f"\n[{idx}] Event ID: {event_id} | Time: {timestamp}\n    Content: {raw_text}")

        return "\n".join(output)

    except Exception as e:
        logger.error(f"Error executing search_incident_logs: {e}")
        return f"Error performing hybrid search for '{query}': {str(e)}"


if __name__ == "__main__":
    # Runs the server over stdio transport (default for MCP clients like Claude Desktop & Cursor)
    mcp.run()