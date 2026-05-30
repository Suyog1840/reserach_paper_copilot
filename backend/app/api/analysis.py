"""
Analysis and synthesis endpoints.

Routes:
    GET  /api/v1/projects/{project_id}/gap-analysis         — get stored gap analysis
    POST /api/v1/projects/{project_id}/gap-analysis         — run/regenerate gap analysis
    GET  /api/v1/projects/{project_id}/literature-review    — get stored literature review
    POST /api/v1/projects/{project_id}/literature-review    — run/regenerate literature review
"""
from __future__ import annotations

import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.deps import (
    get_gap_analysis_repo,
    get_literature_review_repo,
    get_project_repo,
)
from app.agents.base import AgentInput
from app.agents.gap_analysis_agent import GapAnalysisAgent
from app.agents.literature_review_agent import LiteratureReviewAgent
from app.repositories.gap_analysis_repository import GapAnalysisRepository
from app.repositories.literature_review_repository import LiteratureReviewRepository
from app.repositories.project_repository import ProjectRepository

router = APIRouter(
    prefix="/projects/{project_id}",
    tags=["Analysis & Synthesis"],
)


# ── Schemas ───────────────────────────────────────────────────────────────────

class GapItem(BaseModel):
    title: str
    description: str
    evidence: str


class GapAnalysisResponse(BaseModel):
    project_id: uuid.UUID
    methodology_trends: str
    dataset_trends: str
    gaps: list[GapItem]
    unexplored_directions: list[str]
    generated_at: datetime


class ReviewSection(BaseModel):
    heading: str
    markdown_content: str


class LiteratureReviewResponse(BaseModel):
    project_id: uuid.UUID
    title: str
    sections: list[ReviewSection]
    generated_at: datetime


# ── Gap Analysis Routes ────────────────────────────────────────────────────────

@router.get(
    "/gap-analysis",
    response_model=GapAnalysisResponse,
    summary="Get the stored gap analysis for a project",
)
async def get_gap_analysis(
    project_id: uuid.UUID,
    project_repo: ProjectRepository = Depends(get_project_repo),
    gap_repo: GapAnalysisRepository = Depends(get_gap_analysis_repo),
) -> GapAnalysisResponse:
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    gap_obj = await gap_repo.get_by_project_id(project_id)
    if not gap_obj:
        raise HTTPException(
            status_code=404,
            detail="Gap analysis has not been generated for this project yet.",
        )

    analysis_data = gap_obj.analysis
    return GapAnalysisResponse(
        project_id=gap_obj.project_id,
        methodology_trends=analysis_data.get("methodology_trends", ""),
        dataset_trends=analysis_data.get("dataset_trends", ""),
        gaps=analysis_data.get("gaps", []),
        unexplored_directions=analysis_data.get("unexplored_directions", []),
        generated_at=gap_obj.generated_at,
    )


@router.post(
    "/gap-analysis",
    response_model=GapAnalysisResponse,
    summary="Trigger/regenerate gap analysis for a project",
)
async def generate_gap_analysis(
    project_id: uuid.UUID,
    project_repo: ProjectRepository = Depends(get_project_repo),
    gap_repo: GapAnalysisRepository = Depends(get_gap_analysis_repo),
) -> GapAnalysisResponse:
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    agent = GapAnalysisAgent()
    inputs = AgentInput(project_id=project_id)
    
    # Run comparative analysis
    analysis_data = await agent.run(inputs)
    
    # Save to database
    gap_obj = await gap_repo.upsert(project_id, analysis_data)
    
    return GapAnalysisResponse(
        project_id=gap_obj.project_id,
        methodology_trends=analysis_data.get("methodology_trends", ""),
        dataset_trends=analysis_data.get("dataset_trends", ""),
        gaps=analysis_data.get("gaps", []),
        unexplored_directions=analysis_data.get("unexplored_directions", []),
        generated_at=gap_obj.generated_at,
    )


# ── Literature Review Routes ──────────────────────────────────────────────────

@router.get(
    "/literature-review",
    response_model=LiteratureReviewResponse,
    summary="Get the stored literature review for a project",
)
async def get_literature_review(
    project_id: uuid.UUID,
    project_repo: ProjectRepository = Depends(get_project_repo),
    review_repo: LiteratureReviewRepository = Depends(get_literature_review_repo),
) -> LiteratureReviewResponse:
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    review_obj = await review_repo.get_by_project_id(project_id)
    if not review_obj:
        raise HTTPException(
            status_code=404,
            detail="Literature review has not been generated for this project yet.",
        )

    content_data = review_obj.content
    return LiteratureReviewResponse(
        project_id=review_obj.project_id,
        title=content_data.get("title", "Literature Review"),
        sections=content_data.get("sections", []),
        generated_at=review_obj.generated_at,
    )


@router.post(
    "/literature-review",
    response_model=LiteratureReviewResponse,
    summary="Synthesize/regenerate literature review for a project",
)
async def generate_literature_review(
    project_id: uuid.UUID,
    project_repo: ProjectRepository = Depends(get_project_repo),
    review_repo: LiteratureReviewRepository = Depends(get_literature_review_repo),
) -> LiteratureReviewResponse:
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    agent = LiteratureReviewAgent()
    inputs = AgentInput(project_id=project_id)

    # Run literature review synthesis
    content_data = await agent.run(inputs)

    # Save to database
    review_obj = await review_repo.upsert(project_id, content_data)

    return LiteratureReviewResponse(
        project_id=review_obj.project_id,
        title=content_data.get("title", "Literature Review"),
        sections=content_data.get("sections", []),
        generated_at=review_obj.generated_at,
    )
