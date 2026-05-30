"""
Text chunking services for the RAG pipeline.
"""
from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter


class Chunker:
    """Splits a document text into smaller, overlapping chunks suitable for embedding."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 150) -> None:
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""],
        )

    def split_text(self, text: str) -> list[str]:
        """Split a long text string into a list of chunks."""
        if not text:
            return []
        return self.splitter.split_text(text)
