"""
Pydantic v2 request/response schemas.

Naming convention:
  <Model>Create   — request body for POST endpoints
  <Model>Update   — request body for PATCH endpoints (all fields optional)
  <Model>Response — response body (from_attributes=True for ORM objects)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ── Shared base ───────────────────────────────────────────────────────────────


class OrmModel(BaseModel):
    """Base for all response schemas — enables ORM attribute reading."""

    model_config = ConfigDict(from_attributes=True)


# ── Project ───────────────────────────────────────────────────────────────────


class ProjectCreate(BaseModel):
    title: str
    topic: str


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    topic: Optional[str] = None


class ProjectListItem(OrmModel):
    id: uuid.UUID
    title: str
    topic: str
    created_at: datetime
    paper_count: int = 0


class ProjectResponse(OrmModel):
    id: uuid.UUID
    title: str
    topic: str
    created_at: datetime
    updated_at: datetime
    paper_count: int = 0


# ── Paper Metadata ─────────────────────────────────────────────────────────────


class PaperMetadataResponse(OrmModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    datasets: Optional[list[str]] = None
    methods: Optional[list[str]] = None
    keywords: Optional[list[str]] = None


# ── Summary ───────────────────────────────────────────────────────────────────


class SummaryResponse(OrmModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    problem: Optional[str] = None
    methodology: Optional[str] = None
    dataset: Optional[str] = None
    results: Optional[str] = None
    limitations: Optional[str] = None
    future_work: Optional[str] = None
    generated_at: datetime


# ── Paper ─────────────────────────────────────────────────────────────────────


class PaperResponse(OrmModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: Optional[str] = None
    authors: Optional[list[str]] = None
    year: Optional[int] = None
    journal: Optional[str] = None
    conference: Optional[str] = None
    doi: Optional[str] = None
    pdf_path: str
    status: str
    created_at: datetime


class PaperDetailResponse(PaperResponse):
    """Extended paper response with related metadata and summary."""

    metadata: Optional[PaperMetadataResponse] = None
    summary: Optional[SummaryResponse] = None


# ── Status ────────────────────────────────────────────────────────────────────


class PaperStatusResponse(BaseModel):
    paper_id: uuid.UUID
    status: str


# ── Generic ───────────────────────────────────────────────────────────────────


class MessageResponse(BaseModel):
    message: str


# ── ArXiv Discovery & Import ──────────────────────────────────────────────────

class ArxivDiscoveredPaper(BaseModel):
    arxiv_id: str
    title: str
    summary: str
    authors: list[str]
    year: Optional[int] = None
    pdf_url: str


class ArxivImportPayload(BaseModel):
    papers: list[ArxivDiscoveredPaper]

