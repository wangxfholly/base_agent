"""Runtime bootstrap for the reusable agent skeleton."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from agent_framework_skeleton.graph.agent import compile_agent
from agent_framework_skeleton.interaction.hitl import HumanDecision, HumanRequest, HumanResponse
from agent_framework_skeleton.recording.recorder import NoopTaskRecorder, TaskRecorder
from agent_framework_skeleton.runtime.context import AgentRuntimeContext, InteractionPort
from agent_framework_skeleton.tools.base import load_base_tools
from agent_framework_skeleton.tools.registry import DynamicToolRegistry


class NoopInteraction:
    """Default interaction adapter for tests and command-line demos."""

    async def publish_plan(self, plan_view: object, *, phase: str, active_step_id: str | None = None) -> None:
        del plan_view, phase, active_step_id

    async def request_human(self, request: object) -> object:
        if isinstance(request, HumanRequest):
            return HumanResponse(decision=HumanDecision.SUBMITTED, value="")
        return HumanResponse(decision=HumanDecision.SUBMITTED, value="")


@dataclass(slots=True)
class AgentRuntime:
    """Compiled graph plus reusable runtime dependencies."""

    app: Any
    registry: DynamicToolRegistry
    base_tools: list[BaseTool]

    def build_config(
        self,
        *,
        llm: BaseChatModel,
        recorder: TaskRecorder | None = None,
        interaction: InteractionPort | None = None,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        runtime_context = AgentRuntimeContext(
            llm=llm,
            base_tools=self.base_tools,
            registry=self.registry,
            recorder=recorder or NoopTaskRecorder(),
            interaction=interaction or NoopInteraction(),
        )
        configurable: dict[str, Any] = {"runtime_context": runtime_context}
        if thread_id:
            configurable["thread_id"] = thread_id
        return {"configurable": configurable}


def bootstrap_runtime(
    *,
    checkpointer: Any | None = None,
    mcp_tools: list[BaseTool] | None = None,
) -> AgentRuntime:
    """Build the compiled graph and reusable tool registry."""

    registry = DynamicToolRegistry(mcp_tools or [])
    return AgentRuntime(
        app=compile_agent(checkpointer=checkpointer),
        registry=registry,
        base_tools=load_base_tools(),
    )
