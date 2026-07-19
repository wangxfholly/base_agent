"""Runtime dependencies injected into graph nodes through RunnableConfig."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from agent_framework_skeleton.recording.recorder import TaskRecorder
from agent_framework_skeleton.tools.registry import DynamicToolRegistry


class InteractionPort(Protocol):
    """Protocol-facing interaction methods used by graph nodes."""

    async def publish_plan(self, plan_view: object, *, phase: str, active_step_id: str | None = None) -> None:
        ...

    async def request_human(self, request: object) -> object:
        ...


@dataclass(slots=True)
class AgentRuntimeContext:
    """Non-serializable runtime dependencies for one graph invocation."""

    llm: BaseChatModel
    base_tools: list[BaseTool]
    registry: DynamicToolRegistry
    recorder: TaskRecorder
    interaction: InteractionPort
    cancel_checker: Callable[[], bool] | None = None


def get_runtime_context(config: Mapping[str, Any] | None) -> AgentRuntimeContext:
    """Extract the required runtime context from LangGraph config."""

    configurable = config.get("configurable", {}) if config is not None else {}
    context = configurable.get("runtime_context") if isinstance(configurable, Mapping) else None
    if context is None:
        raise RuntimeError("runtime_context is required")
    return cast(AgentRuntimeContext, context)
