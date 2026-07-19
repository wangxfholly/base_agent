"""State models for the reusable plan-execute agent graph."""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Annotated, Any, TypedDict

from langchain_core.messages import HumanMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class StepStatus(str, Enum):
    """Execution status for a plan step."""

    PENDING = "pending"
    RUNNING = "running"
    INTERRUPTED = "interrupted"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"

    @classmethod
    def terminal_values(cls) -> set["StepStatus"]:
        return {cls.SUCCEEDED, cls.FAILED, cls.CANCELED}


class PlanStep(BaseModel):
    """One executable unit in a plan."""

    id: str
    description: str
    required_skills: list[str] = Field(default_factory=list)
    status: StepStatus = StepStatus.PENDING
    result: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)

    def is_terminal(self) -> bool:
        return self.status in StepStatus.terminal_values()


class Plan(BaseModel):
    """Structured plan produced before tool execution."""

    intent: str
    steps: list[PlanStep] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    notice: str = ""

    def next_executable_step(self) -> PlanStep | None:
        for step in self.steps:
            if step.status in {StepStatus.PENDING, StepStatus.RUNNING, StepStatus.INTERRUPTED}:
                return step
        return None

    def is_execution_finished(self) -> bool:
        return bool(self.steps) and all(step.is_terminal() for step in self.steps)

    def collect_results(self) -> dict[str, str]:
        return {step.id: step.result for step in self.steps if step.result}


class AgentState(TypedDict):
    """LangGraph state shared by all graph nodes.

    Runtime objects such as clients, tool registries, recorders, and protocol
    adapters intentionally live in RunnableConfig, not in this serializable state.
    """

    messages: Annotated[list, add_messages]
    original_query: str
    thread_id: str
    plan: Plan | None
    specified_skills: list[str]
    filtered_skills: list[str]
    skill_cache: dict[str, Any]
    current_step_id: str | None
    active_mcp_tool_names: list[str]
    collected_params: dict[str, dict[str, Any]]
    step_results: dict[str, Any]
    execution_count: int
    final_answer: str | None


def create_initial_state(query: str, *, thread_id: str | None = None, **overrides: Any) -> AgentState:
    """Create an initial serializable graph state."""

    state: AgentState = {
        "messages": [HumanMessage(content=query)],
        "original_query": query,
        "thread_id": thread_id or uuid.uuid4().hex[:12],
        "plan": None,
        "specified_skills": [],
        "filtered_skills": [],
        "skill_cache": {},
        "current_step_id": None,
        "active_mcp_tool_names": [],
        "collected_params": {},
        "step_results": {},
        "execution_count": 0,
        "final_answer": None,
    }
    state.update(overrides)
    return state
