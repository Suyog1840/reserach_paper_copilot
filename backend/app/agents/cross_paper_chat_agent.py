"""
Cross-Paper Chat Agent.

Retrieves relevant chunks from all papers in the project and streams grounded answers
including accurate citations.
"""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator
import google.generativeai as genai

from app.agents.base import AgentInput
from app.rag.retriever import Retriever
from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.connection import AsyncSessionLocal
from app.repositories.paper_repository import PaperRepository

logger = get_logger(__name__)


class CrossPaperChatAgent:
    """Agent that performs project-wide RAG-based chat across multiple papers."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model
        self.retriever = Retriever()

    async def run_stream(self, inputs: AgentInput) -> AsyncGenerator[str, None]:
        """
        Stream answers across multiple papers.
        """
        if not inputs.query:
            yield "Error: Query is empty."
            return

        # Fetch paper titles for mapping IDs to names (for citations)
        paper_map = {}
        try:
            async with AsyncSessionLocal() as db:
                paper_repo = PaperRepository(db)
                papers = await paper_repo.list_by_project(inputs.project_id)
                for p in papers:
                    title = p.title or p.pdf_path.split("/")[-1]
                    year_str = f" ({p.year})" if p.year else ""
                    paper_map[p.id] = f"{title}{year_str}"
        except Exception as e:
            logger.error("failed_to_fetch_papers_for_citation_mapping", error=str(e))

        # Retrieve top-8 relevant chunks across the entire project
        chunks = await self.retriever.retrieve(
            project_id=inputs.project_id,
            query=inputs.query,
            k=8,
            paper_id=None,
        )

        if not chunks:
            yield "Based on the papers in this project, I couldn't find any relevant sections to answer your question. Please verify you have uploaded papers and they are finished processing."
            return

        # Assemble context blocks with citations
        context_parts = []
        for i, chunk in enumerate(chunks):
            citation = paper_map.get(chunk["paper_id"], "Unknown Paper")
            context_parts.append(
                f"[Source {i+1} — Paper: {citation}]:\n{chunk['text']}"
            )
        context_text = "\n\n".join(context_parts)

        # Handle mock mode if no API key is provided
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_for_cross_paper_chat")
            mock_text = (
                f"You asked: '{inputs.query}' across this project. (Mock Mode: No Gemini API key provided).\n\n"
                f"Here are the matching sources retrieved from your project:\n\n"
                f"{context_text[:600]}...\n\n"
                f"To get RAG-grounded synthesis and actual citations, configure your GEMINI_API_KEY."
            )
            for word in mock_text.split(" "):
                yield word + " "
                await asyncio.sleep(0.08)
            return

        # Setup structured prompts
        prompt = f"""
You are Research Copilot, a highly knowledgeable AI research assistant.
Your goal is to answer the user's question about the papers in this project using ONLY the provided text snippets (context).

Context:
--------------------------------------------------
{context_text}
--------------------------------------------------

User Question: {inputs.query}

Instructions:
1. Ground your answer strictly in the provided Context.
2. Explicitly cite which sources you are referencing in your statements (e.g. "According to [Paper Title (Year)], ...").
3. Synthesize findings across papers if multiple papers mention the topic.
4. If the context does not contain the answer, state: "Based on the retrieved sections of the papers in this project, I cannot find the answer to this question."
5. Be clear, academic, and professional.
"""

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)

            response = await model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                ),
                stream=True,
            )

            async for chunk in response:
                if chunk.text:
                    yield chunk.text

        except Exception as exc:
            logger.exception("cross_paper_chat_stream_failed", error=str(exc))
            yield f"\n[Error streaming from Gemini API: {exc}]"
