"""
Paper repository — all database queries for papers and related tables.
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Paper


class PaperRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, project_id: uuid.UUID, pdf_path: str) -> Paper:
        paper = Paper(project_id=project_id, pdf_path=pdf_path, status="uploaded")
        self.db.add(paper)
        await self.db.commit()
        await self.db.refresh(paper)
        return paper

    async def get_by_id(self, paper_id: uuid.UUID) -> Paper | None:
        """Fetch a paper with metadata and summary eagerly loaded."""
        result = await self.db.execute(
            select(Paper)
            .where(Paper.id == paper_id)
            .options(
                selectinload(Paper.paper_metadata),
                selectinload(Paper.summary),
            )
        )
        return result.scalar_one_or_none()

    async def list_by_project(self, project_id: uuid.UUID) -> list[Paper]:
        result = await self.db.execute(
            select(Paper)
            .where(Paper.project_id == project_id)
            .options(
                selectinload(Paper.paper_metadata),
                selectinload(Paper.summary),
            )
            .order_by(Paper.created_at.asc())
        )
        return list(result.scalars().all())

    async def save(self, paper: Paper) -> Paper:
        """Persist changes to an already-loaded paper instance."""
        await self.db.commit()
        await self.db.refresh(paper)
        return paper

    async def update_fields(self, paper: Paper, **kwargs: object) -> Paper:
        """Update arbitrary fields and commit."""
        for key, value in kwargs.items():
            setattr(paper, key, value)
        return await self.save(paper)

    async def delete(self, paper: Paper) -> None:
        await self.db.delete(paper)
        await self.db.commit()
