"""
Base types for the agent layer.

Every agent module exposes a `run(inputs: AgentInput) -> AgentOutput` function.
In Phase 8, these functions become LangGraph nodes — the type contract is the same.
"""
from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel


class AgentInput(BaseModel):
    """Shared input base — extend per agent."""

    project_id: uuid.UUID
    paper_id: uuid.UUID | None = None
    query: str | None = None
    context: dict[str, Any] = {}


class AgentOutput(BaseModel):
    """Shared output base — extend per agent."""

    success: bool = True
    agent_name: str
    data: dict[str, Any] = {}
    error: str | None = None
