import os
import logging
from typing import List, Dict, Any
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    LLMContextRecall,
    Faithfulness,
    FactualCorrectness,
)
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from src.storage.neo4j_client import Neo4jClient
from src.storage.elastic_client import ElasticClient
from src.ingestion.extractor import FastEmbedGenerator

logger = logging.getLogger("SentinelEval")


class IncidentRetrievalEvaluator:
    """Evaluates Knowledge Graph and Vector Retrieval accuracy using RAGAS."""

    def __init__(self):
        self.graph_store = Neo4jClient()
        self.vector_store = ElasticClient()
        self.embedder = FastEmbedGenerator()

        # LLM for judging retrieval correctness
        self.eval_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def assemble_context(self, query: str, entity_id: str) -> List[str]:
        """Combines Knowledge Graph context and Elasticsearch logs into a single context array."""
        vector = self.embedder.generate_embedding(query)

        # 1. Fetch vector search context
        elastic_hits = self.vector_store.hybrid_search(query_text=query, query_vector=vector, top_k=3)
        vector_contexts = [hit.get("raw_text", "") for hit in elastic_hits]

        # 2. Fetch graph context
        graph_contexts = self.graph_store.get_entity_context(entity_id=entity_id, limit=5)

        return vector_contexts + graph_contexts

    def run_benchmark(self, golden_dataset: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Executes evaluation against a golden benchmark dataset.

        Sample golden dataset item format:
        {
            "question": "What caused payment-service 500 errors?",
            "entity_id": "payment-service",
            "ground_truth": "PR-101 merged JWT logic changes in auth-service breaking token verification."
        }
        """
        questions = []
        contexts = []
        ground_truths = []

        for item in golden_dataset:
            retrieved_context = self.assemble_context(
                query=item["question"],
                entity_id=item["entity_id"]
            )
            questions.append(item["question"])
            contexts.append(retrieved_context)
            ground_truths.append(item["ground_truth"])

        # Convert to HuggingFace Dataset format required by RAGAS
        eval_dict = {
            "question": questions,
            "contexts": contexts,
            "ground_truth": ground_truths,
        }
        dataset = Dataset.from_dict(eval_dict)

        logger.info(f"Running RAGAS evaluation on {len(golden_dataset)} golden test cases...")

        # Execute evaluation metrics
        results = evaluate(
            dataset=dataset,
            metrics=[
                LLMContextRecall(),
                Faithfulness(),
                FactualCorrectness(),
            ],
            llm=self.eval_llm,
        )

        return results