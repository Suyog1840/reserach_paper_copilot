"""
Shared FastAPI dependencies.

Use these with Depends() in route handlers:
    repo: ProjectRepository = Depends(get_project_repo)
"""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.repositories.paper_repository import PaperRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.gap_analysis_repository import GapAnalysisRepository
from app.repositories.literature_review_repository import LiteratureReviewRepository
from app.services.pdf_parser import PDFParser
from app.services.storage_service import StorageService

# ── Singletons (instantiated once, shared across requests) ─────────────────────
_storage_service = StorageService()
_pdf_parser = PDFParser()


# ── Repository dependencies ───────────────────────────────────────────────────


async def get_project_repo(
    db: AsyncSession = Depends(get_db),
) -> ProjectRepository:
    return ProjectRepository(db)


async def get_paper_repo(
    db: AsyncSession = Depends(get_db),
) -> PaperRepository:
    return PaperRepository(db)


async def get_gap_analysis_repo(
    db: AsyncSession = Depends(get_db),
) -> GapAnalysisRepository:
    return GapAnalysisRepository(db)


async def get_literature_review_repo(
    db: AsyncSession = Depends(get_db),
) -> LiteratureReviewRepository:
    return LiteratureReviewRepository(db)


# ── Service dependencies ──────────────────────────────────────────────────────


def get_storage_service() -> StorageService:
    return _storage_service


def get_pdf_parser() -> PDFParser:
    return _pdf_parser


async def get_metadata_extractor(
    db: AsyncSession = Depends(get_db),
) -> "MetadataExtractorService":
    from app.services.metadata_extractor import MetadataExtractorService
    return MetadataExtractorService(db)

