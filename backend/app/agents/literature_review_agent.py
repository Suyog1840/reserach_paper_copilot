"""
Literature Review Agent.

Synthesizes structural summaries of all ready papers in a project into a cohesive,
publication-grade literature review containing structured markdown sections.
"""
from __future__ import annotations

import json
import google.generativeai as genai

from app.agents.base import AgentInput
from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.connection import AsyncSessionLocal
from app.repositories.paper_repository import PaperRepository

logger = get_logger(__name__)


class LiteratureReviewAgent:
    """Agent that performs RAG-based literature review synthesis across project papers."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model

    async def run(self, inputs: AgentInput) -> dict:
        """
        Synthesize papers and return a structured Literature Review JSON.
        """
        # Fetch summaries of all ready papers
        async with AsyncSessionLocal() as db:
            paper_repo = PaperRepository(db)
            papers = await paper_repo.list_by_project(inputs.project_id)
        
        ready_papers = [p for p in papers if p.status == "ready"]
        if not ready_papers:
            return {
                "title": "Literature Review Workspace",
                "sections": [
                    {
                        "heading": "Overview",
                        "markdown_content": "No papers have been uploaded and processed yet. Please upload papers to generate a review."
                    }
                ]
            }

        # Build combined summary text
        summary_blocks = []
        for p in ready_papers:
            title = p.title or p.pdf_path.split("/")[-1]
            s = p.summary
            if not s:
                continue
            summary_blocks.append(f"""
Paper Citation: {title} ({p.year or 'N/A'}) by {", ".join(p.authors) if p.authors else 'N/A'}
- Problem Statement: {s.problem or 'N/A'}
- Proposed Methodology: {s.methodology or 'N/A'}
- Datasets Utilized: {s.dataset or 'N/A'}
- Key Findings & Results: {s.results or 'N/A'}
- Key Limitations: {s.limitations or 'N/A'}
- Suggested Future Directions: {s.future_work or 'N/A'}
""")
        
        combined_summaries = "\n\n".join(summary_blocks)
        if not combined_summaries:
            return {
                "title": "Literature Review Workspace",
                "sections": [
                    {
                        "heading": "Overview",
                        "markdown_content": "Structural summaries are not yet available. Please wait for papers to finish processing."
                    }
                ]
            }

        # Handle mock mode if no API key is provided
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_for_literature_review")
            return {
                "title": "Synthesis of Selected Literature on Research Domain",
                "sections": [
                    {
                        "heading": "1. Introduction",
                        "markdown_content": "This literature review compares methodologies and results across the uploaded corpus. (Mock Mode: No Gemini API Key configured)."
                    },
                    {
                        "heading": "2. Methodological Synthesis",
                        "markdown_content": "Recent research heavily leverages computational models and deep networks. However, cross-domain robustness remains an open question."
                    },
                    {
                        "heading": "3. Concluding Remarks",
                        "markdown_content": "Further studies should focus on standardizing benchmarks and improving generalization."
                    }
                ]
            }

        # Setup prompt for JSON Mode
        prompt = f"""
You are an expert academic writer. Synthesize the provided structural summaries of research papers in this project into a cohesive, publication-grade academic literature review.
Group findings by themes, compare methodologies, contrast findings, and highlight limitations across the entire paper set.

Input paper summaries:
--------------------------------------------------
{combined_summaries}
--------------------------------------------------

Provide your output in valid JSON matching the following schema structure:
{{
  "title": "A concise, academic title for this literature review synthesis",
  "sections": [
    {{
      "heading": "Section Heading (e.g. 1. Introduction, 2. Methodological Synthesis, 3. Synthesis of Key Results, 4. Discussion & Open Challenges, 5. Conclusion)",
      "markdown_content": "Detailed paragraphs of synthesized academic review text written in professional, markdown-formatted style. Do not just list the papers; synthesize their arguments, compare their methods, and cite the papers using their authors and years."
    }}
  ]
}}
"""

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)

            response = await model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    response_mime_type="application/json",
                ),
            )

            result_dict = json.loads(response.text)
            return result_dict

        except Exception as exc:
            logger.exception("literature_review_generation_failed", error=str(exc))
            return {
                "title": "Literature Review Synthesis",
                "sections": [
                    {
                        "heading": "Generation Error",
                        "markdown_content": f"Failed to connect to Gemini API to synthesize literature review: {exc}"
                    }
                ]
            }
