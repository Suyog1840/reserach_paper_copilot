"""
Project repository — all database queries for the projects table.

Design: repository receives an AsyncSession per request (injected by FastAPI).
Business logic lives in services/API routes, not here.
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Project


class ProjectRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, title: str, topic: str) -> Project:
        project = Project(title=title, topic=topic)
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        """Fetch a project with its papers eagerly loaded."""
        result = await self.db.execute(
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.papers))
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Project]:
        """Fetch all projects ordered by newest first, with paper counts."""
        result = await self.db.execute(
            select(Project)
            .options(selectinload(Project.papers))
            .order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def update(self, project: Project, **kwargs: str) -> Project:
        for key, value in kwargs.items():
            if value is not None:
                setattr(project, key, value)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def delete(self, project: Project) -> None:
        await self.db.delete(project)
        await self.db.commit()
