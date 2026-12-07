"""Embedding generation using Google Gemini free-tier embeddings API (gemini-embedding-001)."""

import math
from typing import List, Optional, Protocol
from google import genai
from google.genai import types
from google.genai.errors import APIError

from core.config import Settings, get_settings
from core.errors import GeminiConfigurationError, raise_for_gemini_api_error


class EmbeddingProvider(Protocol):
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        ...

    def embed_query(self, query: str) -> List[float]:
        ...


def _l2_normalize(vector: List[float]) -> List[float]:
    """L2-normalize embeddings so truncated 1536-dim vectors produce exact cosine similarity."""
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


class GeminiEmbedder:
    """Generates 1536-dimensional vector embeddings via Google's free-tier Gemini API."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        dimensions: int = 1536,
    ):
        if not api_key:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured. Add GEMINI_API_KEY in backend/.env."
            )
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.dimensions = dimensions

    def _embed_batch(self, texts: List[str], task_type: str) -> List[List[float]]:
        if not texts:
            return []
        cleaned = [t.replace("\n", " ").strip() or " " for t in texts]
        try:
            response = self.client.models.embed_content(
                model=self.model,
                contents=cleaned,
                config=types.EmbedContentConfig(
                    output_dimensionality=self.dimensions,
                    task_type=task_type,
                ),
            )
        except APIError as exc:
            raise_for_gemini_api_error(exc, operation="embedding generation")

        vectors: List[List[float]] = []
        for emb in response.embeddings or []:
            values = list(emb.values or [])
            if len(values) != self.dimensions:
                raise RuntimeError(
                    f"Expected {self.dimensions}-dimensional embedding from {self.model}, "
                    f"got {len(values)}."
                )
            vectors.append(_l2_normalize(values))
        return vectors

    def embed_texts(self, texts: List[str], batch_size: int = 50) -> List[List[float]]:
        if not texts:
            return []
        vectors: List[List[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            vectors.extend(self._embed_batch(batch, task_type="RETRIEVAL_DOCUMENT"))
        return vectors

    def embed_query(self, query: str) -> List[float]:
        results = self._embed_batch([query], task_type="RETRIEVAL_QUERY")
        if not results:
            raise RuntimeError("Gemini embedding API returned no vector for query.")
        return results[0]


def get_embedder(settings: Optional[Settings] = None) -> EmbeddingProvider:
    cfg = settings or get_settings()
    return GeminiEmbedder(
        api_key=cfg.GEMINI_API_KEY,
        model=cfg.GEMINI_EMBEDDING_MODEL,
        dimensions=cfg.GEMINI_EMBEDDING_DIMENSIONS,
    )
