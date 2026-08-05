import logging
from typing import List
from fastembed import TextEmbedding
from langchain_openai import ChatOpenAI

from src.ingestion.schemas import ExtractionResult
from src.ingestion.base import EntityExtractor, EmbeddingGenerator

logger = logging.getLogger(__name__)


class LLMEntityExtractor(EntityExtractor):
    """Extracts graph triples using LLM Structured Outputs."""

    def __init__(self, model_name: str = "gpt-4o-mini", api_key: str = None):
        # We initialize the LLM and enforce the Pydantic schema using .with_structured_output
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
            # Invoking the model guarantees returning an ExtractionResult instance
            result: ExtractionResult = self.llm.invoke(f"{system_prompt}\n\nEvent Content: {text}")
            return result
        except Exception as e:
            logger.error(f"Failed to extract entities from text: {e}")
            # Fallback to empty result on error to keep processing resilient
            return ExtractionResult(entities=[], relationships=[])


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