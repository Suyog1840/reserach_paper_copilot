"""
SQLAlchemy 2.0 ORM models using the modern Mapped[] annotation syntax.

All models extend Base from database.connection.
Relationships use cascade="all, delete-orphan" so deleting a project
cascades through papers → chunks/metadata/summaries automatically.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


# ── Project ───────────────────────────────────────────────────────────────────


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    papers: Mapped[list[Paper]] = relationship(
        "Paper", back_populates="project", cascade="all, delete-orphan", lazy="select"
    )
    gap_analysis: Mapped[Optional[GapAnalysis]] = relationship(
        "GapAnalysis",
        back_populates="project",
        uselist=False,
        cascade="all, delete-orphan",
    )
    literature_review: Mapped[Optional[LiteratureReview]] = relationship(
        "LiteratureReview",
        back_populates="project",
        uselist=False,
        cascade="all, delete-orphan",
    )


# ── Paper ─────────────────────────────────────────────────────────────────────


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[Optional[str]] = mapped_column(String(1000))
    authors: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text))
    year: Mapped[Optional[int]] = mapped_column(Integer)
    journal: Mapped[Optional[str]] = mapped_column(String(500))
    conference: Mapped[Optional[str]] = mapped_column(String(500))
    doi: Mapped[Optional[str]] = mapped_column(String(200))
    pdf_path: Mapped[str] = mapped_column(Text, nullable=False)
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    # Status lifecycle: uploaded → processing → ready | failed
    status: Mapped[str] = mapped_column(String(50), default="uploaded", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    project: Mapped[Project] = relationship("Project", back_populates="papers")
    paper_metadata: Mapped[Optional[PaperMetadata]] = relationship(
        "PaperMetadata",
        back_populates="paper",
        uselist=False,
        cascade="all, delete-orphan",
    )
    chunks: Mapped[list[PaperChunk]] = relationship(
        "PaperChunk", back_populates="paper", cascade="all, delete-orphan"
    )
    summary: Mapped[Optional[Summary]] = relationship(
        "Summary",
        back_populates="paper",
        uselist=False,
        cascade="all, delete-orphan",
    )


# ── Paper Metadata ─────────────────────────────────────────────────────────────


class PaperMetadata(Base):
    __tablename__ = "paper_metadata"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    datasets: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text))
    methods: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text))
    keywords: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text))

    paper: Mapped[Paper] = relationship("Paper", back_populates="paper_metadata")


# ── Paper Chunk ───────────────────────────────────────────────────────────────


class PaperChunk(Base):
    __tablename__ = "paper_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[Optional[int]] = mapped_column(Integer)

    paper: Mapped[Paper] = relationship("Paper", back_populates="chunks")


# ── Summary ───────────────────────────────────────────────────────────────────


class Summary(Base):
    __tablename__ = "summaries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    problem: Mapped[Optional[str]] = mapped_column(Text)
    methodology: Mapped[Optional[str]] = mapped_column(Text)
    dataset: Mapped[Optional[str]] = mapped_column(Text)
    results: Mapped[Optional[str]] = mapped_column(Text)
    limitations: Mapped[Optional[str]] = mapped_column(Text)
    future_work: Mapped[Optional[str]] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    paper: Mapped[Paper] = relationship("Paper", back_populates="summary")


# ── Gap Analysis ──────────────────────────────────────────────────────────────


class GapAnalysis(Base):
    __tablename__ = "gap_analysis"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    analysis: Mapped[dict] = mapped_column(JSONB, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    project: Mapped[Project] = relationship("Project", back_populates="gap_analysis")


# ── Literature Review ─────────────────────────────────────────────────────────


class LiteratureReview(Base):
    __tablename__ = "literature_reviews"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    project: Mapped[Project] = relationship("Project", back_populates="literature_review")
