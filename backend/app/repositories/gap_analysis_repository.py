"""
Gap Analysis repository — all database queries for the gap_analysis table.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import GapAnalysis


class GapAnalysisRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_project_id(self, project_id: uuid.UUID) -> GapAnalysis | None:
        """Fetch gap analysis scoped to a project."""
        result = await self.db.execute(
            select(GapAnalysis).where(GapAnalysis.project_id == project_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, project_id: uuid.UUID, analysis: dict) -> GapAnalysis:
        """Create or update gap analysis scoped to a project."""
        existing = await self.get_by_project_id(project_id)
        if existing:
            existing.analysis = analysis
            existing.generated_at = datetime.utcnow()
            gap_obj = existing
        else:
            gap_obj = GapAnalysis(project_id=project_id, analysis=analysis)
            self.db.add(gap_obj)

        await self.db.commit()
        await self.db.refresh(gap_obj)
        return gap_obj

    async def delete(self, gap_obj: GapAnalysis) -> None:
        await self.db.delete(gap_obj)
        await self.db.commit()
