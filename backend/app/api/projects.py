"""
Project CRUD endpoints.

Routes:
    POST   /api/v1/projects/           — create project
    GET    /api/v1/projects/           — list all projects
    GET    /api/v1/projects/{id}       — get project by id
    DELETE /api/v1/projects/{id}       — delete project (cascades papers)
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_project_repo
from app.database.schemas import (
    ProjectCreate,
    ProjectListItem,
    ProjectResponse,
    ProjectUpdate,
)
from app.repositories.project_repository import ProjectRepository

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    repo: ProjectRepository = Depends(get_project_repo),
) -> ProjectResponse:
    """Create a new research project workspace."""
    project = await repo.create(title=payload.title, topic=payload.topic)
    return ProjectResponse(
        id=project.id,
        title=project.title,
        topic=project.topic,
        created_at=project.created_at,
        updated_at=project.updated_at,
        paper_count=0,
    )


@router.get("/", response_model=list[ProjectListItem])
async def list_projects(
    repo: ProjectRepository = Depends(get_project_repo),
) -> list[ProjectListItem]:
    """List all research projects ordered by most recent first."""
    projects = await repo.list_all()
    return [
        ProjectListItem(
            id=p.id,
            title=p.title,
            topic=p.topic,
            created_at=p.created_at,
            paper_count=len(p.papers) if p.papers else 0,
        )
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    repo: ProjectRepository = Depends(get_project_repo),
) -> ProjectResponse:
    """Get a single project by ID."""
    project = await repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project '{project_id}' not found",
        )
    return ProjectResponse(
        id=project.id,
        title=project.title,
        topic=project.topic,
        created_at=project.created_at,
        updated_at=project.updated_at,
        paper_count=len(project.papers) if project.papers else 0,
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    repo: ProjectRepository = Depends(get_project_repo),
) -> ProjectResponse:
    """Update project title or topic."""
    project = await repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    update_data = payload.model_dump(exclude_none=True)
    project = await repo.update(project, **update_data)

    return ProjectResponse(
        id=project.id,
        title=project.title,
        topic=project.topic,
        created_at=project.created_at,
        updated_at=project.updated_at,
        paper_count=len(project.papers) if project.papers else 0,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    repo: ProjectRepository = Depends(get_project_repo),
) -> None:
    """Delete a project and all its associated papers (cascade)."""
    project = await repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    await repo.delete(project)
