"""Protocol adapter helpers for turning client input into graph execution."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from agent_framework_skeleton.graph.state import AgentState, create_initial_state

_THREAD_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


@dataclass(frozen=True, slots=True)
class RunInput:
    """Business-neutral run input from a frontend or API protocol."""

    thread_id: str
    run_id: str
    user_text: str
    specified_skills: list[str] = field(default_factory=list)


def build_checkpoint_thread_id(thread_id: str | None, run_id: str | None = None) -> str:
    """Return the checkpoint thread id used by LangGraph.

    `run_id` is accepted for protocol symmetry, but checkpoint recovery is
    intentionally scoped to `thread_id`.
    """

    del run_id
    normalized = (thread_id or "").strip() or "default-thread"
    if not _THREAD_ID_RE.match(normalized):
        raise ValueError(f"invalid thread_id={normalized!r}")
    return normalized


def build_graph_input(run_input: RunInput) -> AgentState:
    """Convert protocol input into initial graph state."""

    return create_initial_state(
        run_input.user_text,
        thread_id=build_checkpoint_thread_id(run_input.thread_id, run_input.run_id),
        specified_skills=run_input.specified_skills,
    )
