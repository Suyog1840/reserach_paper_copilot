"""
Embedding generation service.

Generates dense vector embeddings using Google's `text-embedding-004` model.
Includes a fallback mock generator for local testing if the API key is unconfigured.
"""
from __future__ import annotations

import random
from typing import Any
import google.generativeai as genai

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GeminiEmbeddingService:
    """Generates vector embeddings using Gemini API (dimension: 3072)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model_name = "models/gemini-embedding-001"
        self.dimension = 3072

    def _get_mock_embedding(self) -> list[float]:
        """Generate a random normalized float list of size 768."""
        vec = [random.uniform(-0.1, 0.1) for _ in range(self.dimension)]
        # Normalize vector
        sq_sum = sum(x * x for x in vec)
        norm = sq_sum ** 0.5 if sq_sum > 0 else 1.0
        return [x / norm for x in vec]

    def _get_mock_embeddings(self, count: int) -> list[list[float]]:
        return [self._get_mock_embedding() for _ in range(count)]

    async def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a search query (uses retrieval_query task type)."""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_using_mock_query_embeddings")
            return self._get_mock_embedding()

        try:
            genai.configure(api_key=self.api_key)
            result = genai.embed_content(
                model=self.model_name,
                content=text,
                task_type="retrieval_query",
            )
            return result["embedding"]
        except Exception as exc:
            logger.exception("embed_query_failed", error=str(exc))
            return self._get_mock_embedding()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of document passages (uses retrieval_document task type)."""
        if not texts:
            return []

        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_using_mock_doc_embeddings")
            return self._get_mock_embeddings(len(texts))

        try:
            genai.configure(api_key=self.api_key)
            # Gemini supports batch embedding calls
            result = genai.embed_content(
                model=self.model_name,
                content=texts,
                task_type="retrieval_document",
            )
            return result["embedding"]
        except Exception as exc:
            logger.exception("embed_documents_failed", error=str(exc))
            return self._get_mock_embeddings(len(texts))
