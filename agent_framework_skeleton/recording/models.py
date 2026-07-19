"""SQLAlchemy table models for framework-level execution recording.

These models keep the reusable Thread -> Task -> Step -> StepDetail shape from
the original service without preserving business-specific account, platform,
scene, or internal identity fields.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, SmallInteger, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for optional framework recording tables."""


def _now() -> datetime:
    return datetime.now()


def _next_version(version: int | None) -> int:
    """SQLAlchemy optimistic-lock version generator."""

    return (version or 0) + 1


class AgentThreadRecord(Base):
    """Conversation thread record.

    A thread groups multiple user tasks and is also the natural checkpoint
    boundary when a concrete product uses LangGraph checkpointing.
    """

    __tablename__ = "agent_thread"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    thread_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, default=None)
    last_active_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
    modify_time: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now, nullable=False)

    __mapper_args__ = {"version_id_col": version, "version_id_generator": _next_version}


class AgentTaskRecord(Base):
    """Single user request execution record."""

    __tablename__ = "agent_task"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    thread_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    run_id: Mapped[str | None] = mapped_column(String(128), default=None)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    status_detail: Mapped[str | None] = mapped_column(String(64), default=None)
    origin_query: Mapped[str | None] = mapped_column(Text, default=None)
    plan_snapshot: Mapped[str | None] = mapped_column(Text, default=None)
    final_answer: Mapped[str | None] = mapped_column(Text, default=None)
    error_message: Mapped[str | None] = mapped_column(Text, default=None)
    metadata_json: Mapped[str | None] = mapped_column(Text, default=None)
    finish_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
    modify_time: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now, nullable=False)

    __mapper_args__ = {"version_id_col": version, "version_id_generator": _next_version}


class AgentStepRecord(Base):
    """Plan step execution record."""

    __tablename__ = "agent_step"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    step_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    task_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    thread_id: Mapped[str | None] = mapped_column(String(128), default=None)
    run_id: Mapped[str | None] = mapped_column(String(128), default=None)
    step_no: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    name: Mapped[str | None] = mapped_column(String(256), default=None)
    result: Mapped[str | None] = mapped_column(Text, default=None)
    error_message: Mapped[str | None] = mapped_column(Text, default=None)
    metadata_json: Mapped[str | None] = mapped_column(Text, default=None)
    finish_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
    modify_time: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now, nullable=False)

    __mapper_args__ = {"version_id_col": version, "version_id_generator": _next_version}


class AgentStepDetailRecord(Base):
    """Detailed event inside a step, such as LLM output, tool call, or HITL."""

    __tablename__ = "agent_step_detail"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    detail_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    step_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    task_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    thread_id: Mapped[str | None] = mapped_column(String(128), default=None)
    run_id: Mapped[str | None] = mapped_column(String(128), default=None)
    detail_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    content: Mapped[str | None] = mapped_column(Text, default=None)
    metadata_json: Mapped[str | None] = mapped_column(Text, default=None)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)
    modify_time: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now, nullable=False)

    __mapper_args__ = {"version_id_col": version, "version_id_generator": _next_version}
