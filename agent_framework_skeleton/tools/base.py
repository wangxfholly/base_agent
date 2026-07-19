"""Business-neutral base tools for the agent graph."""

from __future__ import annotations

import json
from typing import Any, Callable

from langchain_core.tools import BaseTool
from langchain_core.tools import tool as lc_tool
from pydantic import BaseModel, Field

from agent_framework_skeleton.graph.state import AgentState, StepStatus


class CollectMissingParamsArgs(BaseModel):
    """Arguments for asking the user to provide missing information."""

    question: str = Field(description="User-facing question for missing information.")
    missing_params: list[dict[str, Any]] | None = Field(default=None)
    recognized_params: dict[str, Any] | None = Field(default=None)


class ReportProgressArgs(BaseModel):
    """Arguments for a short user-facing progress update."""

    description: str = Field(description="Short progress description.")


class UpdateStepStatusArgs(BaseModel):
    """Arguments for marking a plan step status."""

    step_id: str
    status: StepStatus
    result: str | None = None


def load_base_tools() -> list[BaseTool]:
    """Load stateless base tools available to all executions."""

    @lc_tool(args_schema=CollectMissingParamsArgs)
    def collect_missing_params(
        question: str,
        missing_params: list[dict[str, Any]] | None = None,
        recognized_params: dict[str, Any] | None = None,
    ) -> str:
        """Ask the user to provide missing information before execution can continue."""

        return json.dumps(
            {
                "type": "clarify",
                "question": question,
                "missing_params": missing_params or [],
                "recognized_params": recognized_params or {},
            },
            ensure_ascii=False,
        )

    @lc_tool(args_schema=ReportProgressArgs)
    def report_progress(description: str) -> str:
        """Report execution progress for the active step."""

        return json.dumps({"description": description.strip()}, ensure_ascii=False)

    return [collect_missing_params, report_progress]


def load_executor_tools(state_getter: Callable[[], AgentState]) -> list[BaseTool]:
    """Load stateful executor tools that operate on the current plan."""

    @lc_tool(args_schema=UpdateStepStatusArgs)
    def update_step_status(step_id: str, status: StepStatus, result: str | None = None) -> str:
        """Mark a business step as running, completed, failed, or canceled."""

        state = state_getter()
        plan = state.get("plan")
        if plan is None:
            return json.dumps({"error": "plan is missing"}, ensure_ascii=False)
        step = next((item for item in plan.steps if item.id == step_id), None)
        if step is None:
            return json.dumps({"error": f"step not found: {step_id}"}, ensure_ascii=False)
        step.status = status
        step.result = result or step.result
        return json.dumps({"step_id": step_id, "status": status.value}, ensure_ascii=False)

    return [update_step_status]
