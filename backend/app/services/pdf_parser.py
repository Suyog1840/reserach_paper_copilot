"""
PDF text extraction and cleaning via PyMuPDF (fitz).

Extracts text page-by-page with page markers, then applies
cleaning heuristics to remove common PDF artifacts like:
- Excessive blank lines
- Repeated spaces
- Garbled Unicode sequences
"""
from __future__ import annotations

import re
from pathlib import Path

import fitz  # PyMuPDF

from app.core.logging import get_logger

logger = get_logger(__name__)


class PDFParser:
    """Stateless PDF text extractor. Safe to share across requests."""

    def extract_text(self, pdf_path: Path) -> str:
        """
        Extract full text from a PDF file.

        Returns cleaned text with page markers:
            [Page 1]
            ... content ...

            [Page 2]
            ...
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found at: {pdf_path}")

        text_parts: list[str] = []

        try:
            with fitz.open(str(pdf_path)) as doc:
                logger.info(
                    "pdf_extraction_started",
                    path=str(pdf_path),
                    pages=len(doc),
                )
                for page_num, page in enumerate(doc, start=1):
                    page_text: str = page.get_text("text")  # type: ignore[attr-defined]
                    if page_text.strip():
                        text_parts.append(f"[Page {page_num}]\n{page_text}")

            full_text = "\n\n".join(text_parts)
            cleaned = self._clean_text(full_text)

            logger.info(
                "pdf_extraction_complete",
                path=str(pdf_path),
                char_count=len(cleaned),
            )
            return cleaned

        except Exception as exc:
            logger.error("pdf_extraction_failed", path=str(pdf_path), error=str(exc))
            raise

    def get_page_count(self, pdf_path: Path) -> int:
        with fitz.open(str(pdf_path)) as doc:
            return len(doc)

    # ── Private helpers ────────────────────────────────────────────────────────

    def _clean_text(self, text: str) -> str:
        """Remove common PDF noise while preserving structure."""
        # Collapse 3+ consecutive newlines into two
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Collapse 2+ spaces into one (excluding leading indentation)
        text = re.sub(r"(?<!\n) {2,}", " ", text)
        # Remove soft hyphens and zero-width chars
        text = re.sub(r"[\u00ad\u200b\u200c\u200d\ufeff]", "", text)
        # Normalize unicode (drop encoding errors)
        text = text.encode("utf-8", errors="ignore").decode("utf-8")
        return text.strip()
