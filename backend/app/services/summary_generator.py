"""
Summary generation service.

Coordinates the SummaryAgent and persists the generated summary in the DB.
"""
from __future__ import annotations

import uuid
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentInput
from app.agents.summary_agent import SummaryAgent
from app.database.models import Paper, Summary
from app.core.logging import get_logger

logger = get_logger(__name__)


class SummaryGeneratorService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.agent = SummaryAgent()

    async def generate_and_save(self, paper: Paper) -> bool:
        """
        Run the SummaryAgent on a paper, create or update its Summary record,
        and commit to the database.
        """
        if not paper.raw_text:
            logger.warning("summary_generator_no_raw_text", paper_id=str(paper.id))
            return False

        logger.info("summary_generation_started", paper_id=str(paper.id))
        inputs = AgentInput(
            project_id=paper.project_id,
            paper_id=paper.id,
            context={"raw_text": paper.raw_text},
        )

        output = await self.agent.run(inputs)
        if not output.success or "summary" not in output.data:
            logger.error(
                "summary_generation_agent_failed",
                paper_id=str(paper.id),
                error=output.error,
            )
            return False

        sum_dict = output.data["summary"]

        summary_record = paper.summary
        if not summary_record:
            summary_record = Summary(
                paper_id=paper.id,
                problem=sum_dict.get("problem"),
                methodology=sum_dict.get("methodology"),
                dataset=sum_dict.get("dataset"),
                results=sum_dict.get("results"),
                limitations=sum_dict.get("limitations"),
                future_work=sum_dict.get("future_work"),
            )
            self.db.add(summary_record)
            paper.summary = summary_record
        else:
            summary_record.problem = sum_dict.get("problem")
            summary_record.methodology = sum_dict.get("methodology")
            summary_record.dataset = sum_dict.get("dataset")
            summary_record.results = sum_dict.get("results")
            summary_record.limitations = sum_dict.get("limitations")
            summary_record.future_work = sum_dict.get("future_work")

        await self.db.commit()
        await self.db.refresh(paper)
        logger.info("summary_generation_saved", paper_id=str(paper.id))
        return True
