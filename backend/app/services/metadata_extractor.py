"""
Metadata extraction service.

Coordinates the MetadataAgent and persists the extracted results (title,
authors, year, journal, conference, DOI, datasets, methods, keywords) to the DB.
"""
from __future__ import annotations

import uuid
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentInput
from app.agents.metadata_agent import MetadataAgent
from app.database.models import Paper, PaperMetadata
from app.core.logging import get_logger

logger = get_logger(__name__)


class MetadataExtractorService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.agent = MetadataAgent()

    async def extract_and_save(self, paper: Paper) -> bool:
        """
        Run the MetadataAgent on a paper, update paper fields,
        and save the associated PaperMetadata in the database.
        """
        if not paper.raw_text:
            logger.warning("metadata_extractor_no_raw_text", paper_id=str(paper.id))
            return False

        logger.info("metadata_extraction_started", paper_id=str(paper.id))
        inputs = AgentInput(
            project_id=paper.project_id,
            paper_id=paper.id,
            context={"raw_text": paper.raw_text},
        )

        output = await self.agent.run(inputs)
        if not output.success or "metadata" not in output.data:
            logger.error(
                "metadata_extraction_agent_failed",
                paper_id=str(paper.id),
                error=output.error,
            )
            return False

        meta_dict = output.data["metadata"]

        # 1. Update Paper fields (bibliographical)
        # Handle cases where the extracted values are null/missing gracefully
        paper.title = meta_dict.get("title") or paper.title or "Untitled Paper"
        paper.authors = meta_dict.get("authors") or []
        paper.year = meta_dict.get("year")
        paper.journal = meta_dict.get("journal")
        paper.conference = meta_dict.get("conference")
        paper.doi = meta_dict.get("doi")

        # 2. Update or create PaperMetadata record
        # Eagerly loaded relations or manual query
        metadata_record = paper.paper_metadata
        if not metadata_record:
            metadata_record = PaperMetadata(
                paper_id=paper.id,
                datasets=meta_dict.get("datasets") or [],
                methods=meta_dict.get("methods") or [],
                keywords=meta_dict.get("keywords") or [],
            )
            self.db.add(metadata_record)
            paper.paper_metadata = metadata_record
        else:
            metadata_record.datasets = meta_dict.get("datasets") or []
            metadata_record.methods = meta_dict.get("methods") or []
            metadata_record.keywords = meta_dict.get("keywords") or []

        await self.db.commit()
        await self.db.refresh(paper)
        logger.info("metadata_extraction_saved", paper_id=str(paper.id))
        return True
