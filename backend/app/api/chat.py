"""
Chat routes.

Contains streaming endpoints for single-paper chat and project-wide cross-paper chat.
"""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.deps import get_paper_repo, get_project_repo
from app.agents.base import AgentInput
from app.agents.paper_chat_agent import PaperChatAgent
from app.repositories.paper_repository import PaperRepository
from app.repositories.project_repository import ProjectRepository

router = APIRouter(
    prefix="/projects/{project_id}",
    tags=["Chat"],
)


class ChatRequest(BaseModel):
    query: str


@router.post(
    "/papers/{paper_id}/chat",
    summary="Stream RAG-grounded chat responses for a single paper",
)
async def chat_with_paper(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    request: ChatRequest,
    project_repo: ProjectRepository = Depends(get_project_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
) -> StreamingResponse:
    """
    Stream answers to user questions about a single paper.
    Retrieves relevant paper chunks and asks Gemini to generate answers.
    """
    # Verify project and paper exist
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    paper = await paper_repo.get_by_id(paper_id)
    if not paper or paper.project_id != project_id:
        raise HTTPException(status_code=404, detail="Paper not found")

    if paper.status != "ready":
        raise HTTPException(
            status_code=400,
            detail=f"Paper is not ready for chat (current status: '{paper.status}')",
        )

    agent = PaperChatAgent()
    inputs = AgentInput(
        project_id=project_id,
        paper_id=paper_id,
        query=request.query,
    )

    async def token_generator():
        try:
            async for token in agent.run_stream(inputs):
                yield token
        except Exception as exc:
            yield f"\n[Stream Error: {exc}]"

    return StreamingResponse(
        token_generator(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/plain; charset=utf-8",
        },
    )


@router.post(
    "/chat",
    summary="Stream RAG-grounded chat responses across all papers in the project",
)
async def chat_with_project(
    project_id: uuid.UUID,
    request: ChatRequest,
    project_repo: ProjectRepository = Depends(get_project_repo),
) -> StreamingResponse:
    """
    Stream answers to user questions about all papers in the project.
    """
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    from app.agents.cross_paper_chat_agent import CrossPaperChatAgent
    agent = CrossPaperChatAgent()
    inputs = AgentInput(
        project_id=project_id,
        query=request.query,
    )

    async def token_generator():
        try:
            async for token in agent.run_stream(inputs):
                yield token
        except Exception as exc:
            yield f"\n[Stream Error: {exc}]"

    return StreamingResponse(
        token_generator(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/plain; charset=utf-8",
        },
    )
