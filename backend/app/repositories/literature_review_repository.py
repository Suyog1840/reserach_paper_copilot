"""
Literature Review repository — database operations for the literature_reviews table.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import LiteratureReview


class LiteratureReviewRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_project_id(self, project_id: uuid.UUID) -> LiteratureReview | None:
        """Fetch literature review scoped to a project."""
        result = await self.db.execute(
            select(LiteratureReview).where(LiteratureReview.project_id == project_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, project_id: uuid.UUID, content: dict) -> LiteratureReview:
        """Create or update literature review scoped to a project."""
        existing = await self.get_by_project_id(project_id)
        if existing:
            existing.content = content
            existing.generated_at = datetime.utcnow()
            review_obj = existing
        else:
            review_obj = LiteratureReview(project_id=project_id, content=content)
            self.db.add(review_obj)

        await self.db.commit()
        await self.db.refresh(review_obj)
        return review_obj

    async def delete(self, review_obj: LiteratureReview) -> None:
        await self.db.delete(review_obj)
        await self.db.commit()
