"""
Paper Chat Agent.

RAG-powered chat agent that retrieves relevant chunks from a specific paper
and streams grounded answers using Gemini.
"""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator
import google.generativeai as genai

from app.agents.base import AgentInput
from app.rag.retriever import Retriever
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class PaperChatAgent:
    """Agent that performs RAG-based search on a single paper and streams answers."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model
        self.retriever = Retriever()

    async def run_stream(self, inputs: AgentInput) -> AsyncGenerator[str, None]:
        """
        Retrieve relevant chunks and stream a grounded answer from Gemini.

        Expects `inputs.query` and `inputs.paper_id`.
        """
        if not inputs.paper_id:
            yield "Error: No paper_id provided for single paper chat."
            return

        if not inputs.query:
            yield "Error: Query is empty."
            return

        # Retrieve top-5 relevant chunks scoped to this specific paper
        chunks = await self.retriever.retrieve(
            project_id=inputs.project_id,
            query=inputs.query,
            k=5,
            paper_id=inputs.paper_id,
        )

        # Assemble context block
        context_parts = []
        for i, chunk in enumerate(chunks):
            context_parts.append(f"[Chunk {i+1}]:\n{chunk['text']}")
        context_text = "\n\n".join(context_parts)

        # Handle mock streaming if Gemini API is not configured
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("gemini_api_key_not_configured_for_chat_agent_mock_streaming")
            mock_text = (
                f"You asked: '{inputs.query}'. (Mock Mode: No Gemini API key provided).\n\n"
                f"Here are the retrieved chunks from the paper for your query:\n\n"
                f"{context_text[:500]}...\n\n"
                f"To enable real AI answers, please update the GEMINI_API_KEY in your backend/.env file."
            )
            for word in mock_text.split(" "):
                yield word + " "
                await asyncio.sleep(0.08)
            return

        # Setup prompt
        prompt = f"""
You are Research Copilot, a highly knowledgeable AI research assistant.
Your goal is to answer the user's question about the research paper using ONLY the provided text snippets (context) from the paper.

Context:
--------------------------------------------------
{context_text}
--------------------------------------------------

User Question: {inputs.query}

Instructions:
1. Ground your answer strictly in the provided Context.
2. If the context does not contain the answer, state: "Based on the retrieved sections of this paper, I cannot find the answer to this question." and explain what is missing.
3. Be clear, professional, and academic. Do not make up facts or extrapolate beyond the text.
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
            logger.exception("paper_chat_agent_stream_failed", error=str(exc))
            yield f"\n[Error streaming from Gemini API: {exc}]"
