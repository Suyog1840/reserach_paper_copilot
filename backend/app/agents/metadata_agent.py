"""
Metadata extraction agent.

Uses Gemini with structured JSON output to extract bibliographical metadata
and key concepts (datasets, methods, keywords) from research paper text.
"""
from __future__ import annotations

import json
from typing import Any
import pydantic
import google.generativeai as genai

from app.agents.base import AgentInput, AgentOutput
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class PaperMetadataSchema(pydantic.BaseModel):
    """Pydantic schema passed to Gemini to enforce structured JSON output."""

    title: str
    authors: list[str]
    year: int | None
    journal: str | None
    conference: str | None
    doi: str | None
    datasets: list[str]
    methods: list[str]
    keywords: list[str]


class MetadataAgent:
    """Agent that extracts structured metadata from paper text using Gemini."""

    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.gemini_model
        self.api_key = settings.gemini_api_key

    async def run(self, inputs: AgentInput) -> AgentOutput:
        """
        Extract metadata from a paper.

        The paper's raw text should be passed via `inputs.context["raw_text"]`.
        """
        raw_text = inputs.context.get("raw_text", "")
        if not raw_text:
            return AgentOutput(
                success=False,
                agent_name="MetadataAgent",
                error="No raw_text provided in input context",
            )

        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured")
            # If the user hasn't configured a key, return a clean mock response to keep UI working
            return AgentOutput(
                success=True,
                agent_name="MetadataAgent",
                data={
                    "metadata": {
                        "title": "Mock Paper: " + raw_text[:100].replace("\n", " ") + "...",
                        "authors": ["Author One", "Author Two"],
                        "year": 2026,
                        "journal": "Mock Journal of AI Research",
                        "conference": None,
                        "doi": "10.1234/mock.doi",
                        "datasets": ["MockDataset-v1"],
                        "methods": ["MockAlgorithm", "Linear Regression"],
                        "keywords": ["AI Research", "NLP"],
                    }
                },
            )

        # Configure client
        genai.configure(api_key=self.api_key)

        # Extract only the first 15,000 characters as metadata is located at the start of the paper
        sample_text = raw_text[:15000]

        prompt = f"""
You are a research assistant tasked with extracting structured metadata from a research paper's text.
Below is the beginning portion of the research paper:
--------------------------------------------------
{sample_text}
--------------------------------------------------

Extract the metadata conforming to the requested schema. Ensure all fields are filled accurately.
If the publication year is not clearly specified, try to infer it from reference list or citations if visible, or leave it null.
"""

        try:
            model = genai.GenerativeModel(self.model_name)
            # Run blocking call in executor? Since we run this in a background task thread, standard calling is fine.
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    response_mime_type="application/json",
                    response_schema=PaperMetadataSchema,
                    temperature=0.1,
                ),
            )

            result_json = json.loads(response.text)
            logger.info("metadata_extraction_success", paper_id=str(inputs.paper_id))

            return AgentOutput(
                success=True,
                agent_name="MetadataAgent",
                data={"metadata": result_json},
            )

        except Exception as exc:
            logger.exception("metadata_extraction_failed", error=str(exc))
            return AgentOutput(
                success=False,
                agent_name="MetadataAgent",
                error=f"Gemini API call failed: {exc}",
            )
