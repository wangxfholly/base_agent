"""Recording port for task, step, LLM, tool, and HITL lifecycle events."""

from __future__ import annotations

from typing import Any, Protocol


class TaskRecorder(Protocol):
    """Business-neutral recording interface used by graph nodes."""

    task_id: str

    def start_task(self, plan: object | None = None) -> None:
        ...

    def start_step(self, step_id: str, description: str) -> None:
        ...

    def finish_step(self, step_id: str, *, status: str, result: str = "", error: str = "") -> None:
        ...

    def interrupt_task(self, *, reason: str, plan: object | None = None) -> None:
        ...

    def finish_task(self, *, status: str, final_answer: str = "", error: str = "", plan: object | None = None) -> None:
        ...

    def record_llm(self, *, output_text: str, response: object | None = None, model: str = "") -> None:
        ...

    def record_tool_call(
        self,
        *,
        tool_name: str,
        tool_args: dict[str, Any],
        tool_output: str = "",
        error: str = "",
    ) -> None:
        ...


class NoopTaskRecorder:
    """Default recorder for tests and local demos."""

    def __init__(self, task_id: str = "noop_task") -> None:
        self.task_id = task_id

    def start_task(self, plan: object | None = None) -> None:
        del plan

    def start_step(self, step_id: str, description: str) -> None:
        del step_id, description

    def finish_step(self, step_id: str, *, status: str, result: str = "", error: str = "") -> None:
        del step_id, status, result, error

    def interrupt_task(self, *, reason: str, plan: object | None = None) -> None:
        del reason, plan

    def finish_task(self, *, status: str, final_answer: str = "", error: str = "", plan: object | None = None) -> None:
        del status, final_answer, error, plan

    def record_llm(self, *, output_text: str, response: object | None = None, model: str = "") -> None:
        del output_text, response, model

    def record_tool_call(
        self,
        *,
        tool_name: str,
        tool_args: dict[str, Any],
        tool_output: str = "",
        error: str = "",
    ) -> None:
        del tool_name, tool_args, tool_output, error
