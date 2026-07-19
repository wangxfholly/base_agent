"""API schemas for the skeleton chat endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Minimal request needed to run the skeleton graph."""

    thread_id: str = Field(default="default-thread")
    query: str
    specified_skills: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Minimal graph response."""

    thread_id: str
    final_answer: str | None = None
