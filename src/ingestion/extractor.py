import logging
import re
from typing import List
from fastembed import TextEmbedding
from langchain_openai import ChatOpenAI

from src.ingestion.schemas import ExtractionResult, EntityNode, RelationshipEdge
from src.ingestion.base import EntityExtractor, EmbeddingGenerator

logger = logging.getLogger(__name__)


class LLMEntityExtractor(EntityExtractor):
    """Extracts graph triples using LLM Structured Outputs."""

    def __init__(self, model_name: str = "gpt-4o-mini", api_key: str = None):
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0,
            api_key=api_key
        ).with_structured_output(ExtractionResult)

    def extract(self, text: str) -> ExtractionResult:
        system_prompt = (
            "You are an expert SRE Knowledge Graph extractor. "
            "Extract all microservices, developers, pull requests, commits, and error types "
            "from the log/event text. Define clear, directed UPPERCASE relationships "
            "such as 'DEPENDS_ON', 'MODIFIED', 'MERGED', 'BROKE', or 'DEPLOYED'."
        )

        try:
            result: ExtractionResult = self.llm.invoke(f"{system_prompt}\n\nEvent Content: {text}")
            return result
        except Exception as e:
            logger.error(f"Failed to extract entities from text: {e}")
            return ExtractionResult(entities=[], relationships=[])


class RuleBasedEntityExtractor(EntityExtractor):
    """Extracts graph triples using regex/keyword rules. No LLM required."""

    SERVICE_PATTERN = re.compile(r'\b([a-z]+-?(?:service|api|gateway|worker))\b', re.IGNORECASE)
    PR_PATTERN = re.compile(r'\b(PR[- ]?\d+)\b', re.IGNORECASE)
    DEV_PATTERN = re.compile(r'\b([a-z]+_[a-z]+)\b', re.IGNORECASE)
    ERROR_PATTERN = re.compile(r'\b(NullPointerException|TimeoutException|ConnectionRefusedError|OutOfMemoryError|500 Internal Server Error|502 Bad Gateway|503 Service Unavailable|401 Unauthorized|403 Forbidden)\b', re.IGNORECASE)
    ACTION_MAP = {
        'merged': 'MERGED',
        'deployed': 'DEPLOYED',
        'broke': 'BROKE',
        'modified': 'MODIFIED',
        'depends on': 'DEPENDS_ON',
        'caused': 'CAUSED',
        'fixed': 'FIXED',
    }

    def extract(self, text: str) -> ExtractionResult:
        entities: List[EntityNode] = []
        relationships: List[RelationshipEdge] = []
        entity_ids: set = set()

        def add_entity(eid: str, etype: str, ename: str) -> str:
            eid = eid.lower().replace(' ', '-')
            if eid not in entity_ids:
                entities.append(EntityNode(id=eid, type=etype, name=ename))
                entity_ids.add(eid)
            return eid

        for m in self.PR_PATTERN.finditer(text):
            pr_id = m.group(1).upper().replace(' ', '-')
            add_entity(pr_id, 'PullRequest', pr_id)

        for m in self.SERVICE_PATTERN.finditer(text):
            svc = m.group(1).lower()
            add_entity(svc, 'Microservice', svc)

        for m in self.DEV_PATTERN.finditer(text):
            dev = m.group(1).lower()
            add_entity(dev, 'Developer', dev)

        for m in self.ERROR_PATTERN.finditer(text):
            err = m.group(1)
            add_entity(err.lower().replace(' ', '-'), 'ErrorType', err)

        text_lower = text.lower()
        for keyword, relation in self.ACTION_MAP.items():
            if keyword in text_lower:
                prs = [e for e in entities if e.type == 'PullRequest']
                devs = [e for e in entities if e.type == 'Developer']
                svcs = [e for e in entities if e.type == 'Microservice']
                errs = [e for e in entities if e.type == 'ErrorType']

                if relation == 'MERGED' and prs and devs:
                    relationships.append(RelationshipEdge(source=prs[0].id, relation=relation, target=devs[0].id))
                elif relation == 'DEPLOYED' and prs and svcs:
                    relationships.append(RelationshipEdge(source=prs[0].id, relation=relation, target=svcs[0].id))
                elif relation in ('BROKE', 'CAUSED') and svcs and errs:
                    relationships.append(RelationshipEdge(source=svcs[0].id, relation=relation, target=errs[0].id))
                elif relation == 'MODIFIED' and prs and svcs:
                    relationships.append(RelationshipEdge(source=prs[0].id, relation=relation, target=svcs[0].id))
                elif relation == 'DEPENDS_ON' and len(svcs) >= 2:
                    relationships.append(RelationshipEdge(source=svcs[0].id, relation=relation, target=svcs[1].id))
                elif relation == 'FIXED' and prs and errs:
                    relationships.append(RelationshipEdge(source=prs[0].id, relation=relation, target=errs[0].id))

        logger.info(f"[RuleBased] Extracted {len(entities)} entities, {len(relationships)} relationships")
        return ExtractionResult(entities=entities, relationships=relationships)


# ------------------------------------------------------------------
# 2. Concrete Embedding Generator (Local ONNX Model)
# ------------------------------------------------------------------
class FastEmbedGenerator(EmbeddingGenerator):
    """
    Generates 384-dimensional dense vectors locally using FastEmbed.
    Runs on CPU/Apple Silicon using ONNX runtime under the hood.
    """

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        # BAAI/bge-small-en-v1.5 produces exactly 384 dimensions
        self.model = TextEmbedding(model_name=model_name)

    def generate_embedding(self, text: str) -> List[float]:
        try:
            # fastembed returns a generator of numpy arrays
            embeddings = list(self.model.embed([text]))
            return embeddings[0].tolist()
        except Exception as e:
            logger.exception(f"Failed to generate vector embedding: {e}")
            # Return zero-vector fallback matching 384 dimensions
            return [0.0] * 384