"""FastAPI router for the business-neutral agent skeleton."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter
from langchain_core.language_models import BaseChatModel

from agent_framework_skeleton.api.schemas import ChatRequest, ChatResponse
from agent_framework_skeleton.graph.state import create_initial_state
from agent_framework_skeleton.runtime.bootstrap import AgentRuntime


def create_chat_router(runtime: AgentRuntime, llm_factory: Callable[[], BaseChatModel]) -> APIRouter:
    """Create a minimal chat router backed by the compiled graph."""

    router = APIRouter(prefix="/chat")

    @router.post("/completions", response_model=ChatResponse)
    async def completions(request: ChatRequest) -> ChatResponse:
        state = create_initial_state(
            request.query,
            thread_id=request.thread_id,
            specified_skills=request.specified_skills,
        )
        config = runtime.build_config(llm=llm_factory(), thread_id=request.thread_id)
        result = await runtime.app.ainvoke(state, config=config)
        return ChatResponse(
            thread_id=request.thread_id,
            final_answer=result.get("final_answer"),
        )

    return router
