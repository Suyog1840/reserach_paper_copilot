"""
Gap Analysis Agent.

Compares summaries of all ready papers in a project and analyzes methodologies,
limitations, and future directions to identify research gaps.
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


class GapAnalysisAgent:
    """Agent that performs project-wide research gap analysis using paper summaries."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model

    async def run(self, inputs: AgentInput) -> dict:
        """
        Compare summaries and return a structured Gap Analysis JSON.
        """
        # Fetch summaries of all ready papers
        async with AsyncSessionLocal() as db:
            paper_repo = PaperRepository(db)
            papers = await paper_repo.list_by_project(inputs.project_id)
        
        ready_papers = [p for p in papers if p.status == "ready"]
        if not ready_papers:
            return {
                "methodology_trends": "No papers are processed yet.",
                "dataset_trends": "Upload papers to generate trends.",
                "gaps": [],
                "unexplored_directions": []
            }

        # Build combined summary text
        summary_blocks = []
        for p in ready_papers:
            title = p.title or p.pdf_path.split("/")[-1]
            s = p.summary
            if not s:
                continue
            summary_blocks.append(f"""
Paper: "{title}" (Year: {p.year or 'N/A'}, Authors: {", ".join(p.authors) if p.authors else 'N/A'})
- Problem: {s.problem or 'N/A'}
- Methodology: {s.methodology or 'N/A'}
- Datasets: {s.dataset or 'N/A'}
- Results: {s.results or 'N/A'}
- Limitations: {s.limitations or 'N/A'}
- Future Work: {s.future_work or 'N/A'}
""")
        
        combined_summaries = "\n\n".join(summary_blocks)
        if not combined_summaries:
            return {
                "methodology_trends": "No structural summaries have been generated for the papers yet.",
                "dataset_trends": "Please wait for paper parsing to complete.",
                "gaps": [],
                "unexplored_directions": []
            }

        # Handle mock mode if no API key is provided
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_for_gap_analysis")
            return {
                "methodology_trends": "Deep learning and statistical models are widely used (Mock Mode).",
                "dataset_trends": "Benchmarked datasets are utilized across the papers.",
                "gaps": [
                    {
                        "title": "Cross-domain evaluation validation",
                        "description": "Lack of evaluation of models across different geographies or distributions.",
                        "evidence": "Mentioned as a general limitation in uploaded papers."
                    }
                ],
                "unexplored_directions": [
                    "Perform testing across multiple independent open-source benchmarks",
                    "Evaluate model inference speeds on edge devices"
                ]
            }

        # Setup prompt for JSON Mode
        prompt = f"""
You are a senior academic research reviewer.
Analyze the following summaries of papers uploaded to the user's research workspace and identify:
1. Methodology Trends: What methods are heavily explored and compared.
2. Dataset Trends: Which datasets are commonly used or missing.
3. Research Gaps: Unresolved questions, limitations, or holes in the current literature based on their combined constraints and future works.
4. Unexplored Directions: Specific suggestions for next steps.

Input paper summaries:
--------------------------------------------------
{combined_summaries}
--------------------------------------------------

Provide your output in valid JSON matching the following schema structure:
{{
  "methodology_trends": "detailed string summarizing methodologies used",
  "dataset_trends": "detailed string summarizing dataset usage and missing data features",
  "gaps": [
    {{
      "title": "short descriptive title of the gap",
      "description": "explanation of what the gap is",
      "evidence": "which papers' limitations or future work point to this gap"
    }}
  ],
  "unexplored_directions": [
    "specific actionable research idea 1",
    "specific actionable research idea 2"
  ]
}}
"""

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)

            response = await model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )

            # Parse response text into dictionary
            result_dict = json.loads(response.text)
            return result_dict

        except Exception as exc:
            logger.exception("gap_analysis_generation_failed", error=str(exc))
            # Fallback format
            return {
                "methodology_trends": "Error generating trends.",
                "dataset_trends": "Error parsing dataset analysis.",
                "gaps": [
                    {
                        "title": "Analysis Generation Error",
                        "description": f"Failed to connect to Gemini: {exc}",
                        "evidence": "N/A"
                    }
                ],
                "unexplored_directions": []
            }
