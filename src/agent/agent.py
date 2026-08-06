# src/agent/sre_agent.py
import logging
from typing import List
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage

from src.storage.neo4j_client import Neo4jClient
from src.storage.elastic_client import ElasticClient
from src.ingestion.extractor import FastEmbedGenerator

logger = logging.getLogger("SREAgent")

# 1. Instantiate Storage Clients
graph_store = Neo4jClient()
vector_store = ElasticClient()
embedder = FastEmbedGenerator()


# 2. Define Tools using LangChain @tool decorator
@tool
def get_entity_blast_radius(entity_id: str, limit: int = 10) -> str:
    """
    Traverses the Neo4j Knowledge Graph to retrieve upstream and downstream
    dependencies for a given microservice, PR, developer, or incident ID.
    Use this to find what depends on a service or what modified it.
    """
    try:
        relationships = graph_store.get_entity_context(entity_id=entity_id, limit=limit)
        if not relationships:
            return f"No graph dependencies found for entity: '{entity_id}'."
        return "\n".join(relationships)
    except Exception as e:
        return f"Error querying Knowledge Graph: {str(e)}"


@tool
def search_incident_logs(query: str, top_k: int = 5) -> str:
    """
    Executes hybrid search (keyword + 384-dim vector search) over Elasticsearch
    incident logs, PR descriptions, Slack messages, and PagerDuty alerts.
    Use this to find error messages, commit logs, or chat discussions.
    """
    try:
        vector = embedder.generate_embedding(query)
        results = vector_store.hybrid_search(query_text=query, query_vector=vector, top_k=top_k)
        if not results:
            return f"No logs matched query: '{query}'."

        output = []
        for hit in results:
            output.append(f"[{hit.get('event_id')}] {hit.get('raw_text')}")
        return "\n\n".join(output)
    except Exception as e:
        return f"Error performing hybrid search: {str(e)}"


# 3. The Autonomous SRE Agent Class
class SREAgent:
    """
    Autonomous ReAct Agent that receives arbitrary SRE alerts or questions,
    dynamically selects MCP/Storage tools, and determines root cause analysis.
    """

    def __init__(self, model_name: str = "gpt-4o"):
        self.tools = [get_entity_blast_radius, search_incident_logs]
        # Bind tools to OpenAI Chat Model
        self.llm = ChatOpenAI(model=model_name, temperature=0).bind_tools(self.tools)

        self.system_prompt = (
            "You are an expert Autonomous SRE Incident Investigator.\n"
            "Your job is to investigate production alerts and identify root causes.\n"
            "Follow these guidelines:\n"
            "1. Search logs using 'search_incident_logs' for error symptoms or recent commits.\n"
            "2. Use 'get_entity_blast_radius' to trace service dependencies and blast radius.\n"
            "3. Synthesize findings into a Root Cause Analysis (RCA) including: \n"
            "   - Identified Incident\n"
            "   - Triggering Action (PR/Commit/Deploy)\n"
            "   - Culprit Author/Service\n"
            "   - Recommended Remediation"
        )

    def investigate(self, user_prompt: str) -> str:
        """Runs the multi-step tool-calling agent loop until a final answer is reached."""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=user_prompt)
        ]

        logger.info(f"Agent starting investigation for: '{user_prompt}'")

        # Tool-execution loop (max 5 iterations)
        for step in range(5):
            response = self.llm.invoke(messages)
            messages.append(response)

            # If the model didn't ask to call any tools, it has reached its final RCA conclusion
            if not response.tool_calls:
                logger.info("Agent reached final diagnosis.")
                return response.content

            # Execute requested tool calls dynamically
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                logger.info(f"Agent invoking tool: [{tool_name}] with args: {tool_args}")

                # Execute tool matching the call name
                tool_output = "Tool not found"
                if tool_name == "get_entity_blast_radius":
                    tool_output = get_entity_blast_radius.invoke(tool_args)
                elif tool_name == "search_incident_logs":
                    tool_output = search_incident_logs.invoke(tool_args)

                # Append tool result back to message history for the LLM to inspect
                from langchain_core.messages import ToolMessage
                messages.append(ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"]))

        return "Agent reached maximum investigation steps without concluding."