"""
Retriever class for the RAG pipeline.

Integrates Query Embedder and FAISS Vector Search with scoping support.
"""
from __future__ import annotations

import uuid
from typing import Any

from app.rag.embeddings import GeminiEmbeddingService
from app.rag.faiss_store import FAISSStore


class Retriever:
    """Retrieves context chunks from FAISS vector indices for RAG."""

    def __init__(self) -> None:
        self.embeddings = GeminiEmbeddingService()

    async def retrieve(
        self,
        project_id: uuid.UUID,
        query: str,
        k: int = 5,
        paper_id: uuid.UUID | None = None,
    ) -> list[dict[str, Any]]:
        """
        Embed the user query and search the project's vector index.

        Restricts results to `paper_id` if provided.
        """
        if not query:
            return []

        # Embed user query
        query_embedding = await self.embeddings.embed_query(query)

        # Load FAISS index for this project
        store = FAISSStore(project_id)

        # Retrieve relevant chunks
        return store.search(query_embedding, k=k, paper_id=paper_id)
