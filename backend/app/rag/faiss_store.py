"""
FAISS Vector Store wrapper.

Manages local FAISS indexes and index-to-chunk metadata mapping files
on a per-project basis.
"""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

import faiss
import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class FAISSStore:
    """Wrapper around FAISS IndexFlatIP (Inner Product/Cosine Similarity) + mapping metadata."""

    def __init__(self, project_id: uuid.UUID) -> None:
        self.project_id = project_id
        settings = get_settings()
        self.dir_path = settings.faiss_path / str(project_id)
        self.index_file = self.dir_path / "index.faiss"
        self.mapping_file = self.dir_path / "mapping.json"
        self.dimension = 3072

        self.index: faiss.IndexFlatIP | None = None
        self.mapping: list[dict[str, str | int]] = []

        self._load_or_init()

    def _load_or_init(self) -> None:
        """Load index and mapping from disk, or initialize empty."""
        os.makedirs(self.dir_path, exist_ok=True)

        if os.path.exists(self.index_file) and os.path.exists(self.mapping_file):
            try:
                self.index = faiss.read_index(str(self.index_file))
                with open(self.mapping_file, "r", encoding="utf-8") as f:
                    self.mapping = json.load(f)
                logger.info("faiss_index_loaded", project_id=str(self.project_id), count=len(self.mapping))
            except Exception as exc:
                logger.exception("faiss_index_load_failed_reinitializing", error=str(exc))
                self._init_empty()
        else:
            self._init_empty()

    def _init_empty(self) -> None:
        """Initialize empty index and mapping."""
        # IndexFlatIP calculates inner product. For normalized vectors, this is cosine similarity.
        self.index = faiss.IndexFlatIP(self.dimension)
        self.mapping = []

    def save(self) -> None:
        """Save index and mapping files to disk."""
        if self.index is None:
            return

        try:
            faiss.write_index(self.index, str(self.index_file))
            with open(self.mapping_file, "w", encoding="utf-8") as f:
                json.dump(self.mapping, f, ensure_ascii=False, indent=2)
            logger.info("faiss_index_saved", project_id=str(self.project_id), count=len(self.mapping))
        except Exception as exc:
            logger.exception("faiss_index_save_failed", error=str(exc))

    def add_chunks(
        self,
        paper_id: uuid.UUID,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> None:
        """Add list of chunks and their embedding vectors to the index and mapping."""
        if not chunks or not embeddings:
            return

        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings length must match")

        # Convert to float32 numpy array
        embs_np = np.array(embeddings, dtype=np.float32)
        # Normalize for Inner Product (Cosine similarity)
        faiss.normalize_L2(embs_np)

        # Add to index
        self.index.add(embs_np)

        # Add to mapping metadata
        for idx, chunk_text in enumerate(chunks):
            self.mapping.append(
                {
                    "paper_id": str(paper_id),
                    "chunk_index": idx,
                    "text": chunk_text,
                }
            )

        self.save()

    def remove_paper(self, paper_id: uuid.UUID) -> None:
        """
        Remove paper's chunks from index by rebuilding the index.

        FAISS doesn't support deleting arbitrary rows efficiently in simple indexes.
        So we just filter out the mapping and rebuild.
        """
        paper_id_str = str(paper_id)
        if not any(item["paper_id"] == paper_id_str for item in self.mapping):
            return

        logger.info("faiss_index_removing_paper", paper_id=paper_id_str)

        # Re-collect all embeddings that are NOT belonging to the deleted paper
        # To do this, we read vectors back or recreate. Rebuilding from database chunks
        # is the most robust way, but we can do a quick memory reconstruction if we want:
        # Since we use Flat index, we can reconstruct the vectors:
        if self.index.ntotal == 0:
            self._init_empty()
            self.save()
            return

        # Reconstruct all vectors from the index
        all_vectors = []
        for i in range(self.index.ntotal):
            all_vectors.append(self.index.reconstruct(i))

        # Filter
        keep_vectors = []
        keep_mapping = []
        for idx, item in enumerate(self.mapping):
            if item["paper_id"] != paper_id_str:
                keep_vectors.append(all_vectors[idx])
                keep_mapping.append(item)

        # Rebuild
        self.index = faiss.IndexFlatIP(self.dimension)
        if keep_vectors:
            # Vectors were already normalized when originally added — do NOT re-normalize
            embs_np = np.array(keep_vectors, dtype=np.float32)
            self.index.add(embs_np)
        self.mapping = keep_mapping
        self.save()

    def search(
        self,
        query_embedding: list[float],
        k: int = 5,
        paper_id: uuid.UUID | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar chunks.

        If paper_id is supplied, restricts results to that paper.
        """
        if self.index is None or self.index.ntotal == 0:
            return []

        # Convert query embedding to numpy array
        query_np = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_np)

        # Search k * 2 elements if filtering by paper_id, to ensure we get enough candidates
        search_k = k
        if paper_id is not None:
            search_k = min(self.index.ntotal, k * 5)

        distances, indices = self.index.search(query_np, search_k)

        results = []
        paper_id_str = str(paper_id) if paper_id else None

        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue

            if idx >= len(self.mapping):
                continue

            item = self.mapping[idx]

            # Filter by paper_id if specified
            if paper_id_str and item["paper_id"] != paper_id_str:
                continue

            results.append(
                {
                    "paper_id": uuid.UUID(item["paper_id"]),
                    "chunk_index": item["chunk_index"],
                    "text": item["text"],
                    "score": float(dist),  # Score between -1 and 1
                }
            )

            if len(results) >= k:
                break

        return results
