"""Reusable graph nodes for the plan-execute agent skeleton."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent_framework_skeleton.graph.state import AgentState, Plan, PlanStep, StepStatus
from agent_framework_skeleton.interaction.hitl import HumanDecision, HumanRequest, HumanRequestKind, HumanResponse
from agent_framework_skeleton.runtime.context import get_runtime_context
from agent_framework_skeleton.tools.base import load_executor_tools

HITL_TOOL_NAME = "collect_missing_params"
UPDATE_STEP_STATUS_TOOL_NAME = "update_step_status"


async def task_pre_process(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Start a task and create an empty plan shell."""

    context = get_runtime_context(config)
    plan = Plan(intent=state["original_query"])
    context.recorder.start_task(plan)
    return {"plan": plan}


async def skill_process(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Filter user-visible skills and preload explicitly requested skills."""

    context = get_runtime_context(config)
    specified = state.get("specified_skills", [])
    active_tool_names = context.registry.register_tools(specified)
    return {
        "filtered_skills": specified,
        "active_mcp_tool_names": active_tool_names,
    }


async def planner(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Create a structured plan.

    Replace this function with a JSON-mode LLM planner in a concrete product.
    The skeleton keeps a deterministic fallback so the graph can compile and run
    without business prompts.
    """

    query = state["original_query"].strip()
    if not query:
        return {"final_answer": "No request was provided."}

    step = PlanStep(id="step_1", description=query)
    return {"plan": Plan(intent=query, steps=[step])}


async def preload_planned_skills(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Activate tools declared by planned skills."""

    context = get_runtime_context(config)
    plan = state.get("plan")
    required_skills = plan.required_skills if plan is not None else []
    registered = context.registry.register_tools(required_skills)
    active_tool_names = _merge_tool_names(state.get("active_mcp_tool_names", []), registered)
    return {"active_mcp_tool_names": active_tool_names}


async def show_plan(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Publish the current plan to the protocol adapter."""

    context = get_runtime_context(config)
    await context.interaction.publish_plan(state.get("plan"), phase="planning", active_step_id=None)
    return {}


async def execute_agent_node(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Ask the LLM which tool to call for the current step."""

    context = get_runtime_context(config)
    plan = state.get("plan")
    if plan is None:
        return {"final_answer": "No plan is available."}

    current_step = plan.next_executable_step()
    if current_step is None:
        return collect_results(state)

    if current_step.status == StepStatus.PENDING:
        current_step.status = StepStatus.RUNNING
        context.recorder.start_step(current_step.id, current_step.description)

    executor_tools = load_executor_tools(lambda: state)
    dynamic_tools = context.registry.get_active_tools_by_names(state.get("active_mcp_tool_names", []))
    all_tools = list(context.base_tools) + executor_tools + dynamic_tools
    llm_with_tools = context.llm.bind_tools(all_tools)
    response = await llm_with_tools.ainvoke(state["messages"])
    context.recorder.record_llm(output_text=str(getattr(response, "content", ""))[:2000], response=response)
    return {
        "messages": [response],
        "plan": plan,
        "current_step_id": current_step.id,
        "execution_count": state.get("execution_count", 0) + 1,
    }


async def execute_tools_node(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Execute non-HITL tool calls returned by the LLM."""

    context = get_runtime_context(config)
    last_message = state["messages"][-1]
    tool_calls = getattr(last_message, "tool_calls", []) or []
    tools_by_name = {
        tool.name: tool
        for tool in list(context.base_tools)
        + load_executor_tools(lambda: state)
        + context.registry.get_active_tools_by_names(state.get("active_mcp_tool_names", []))
    }

    tool_messages: list[ToolMessage] = []
    for tool_call in tool_calls:
        tool_name = tool_call.get("name", "")
        if tool_name == HITL_TOOL_NAME or _is_write_tool(tools_by_name.get(tool_name)):
            continue

        tool = tools_by_name.get(tool_name)
        tool_call_id = tool_call.get("id", "")
        args = tool_call.get("args") or {}
        if tool is None:
            content = json.dumps({"error": f"tool not found: {tool_name}"}, ensure_ascii=False)
            tool_messages.append(ToolMessage(content=content, tool_call_id=tool_call_id))
            continue

        try:
            result = await tool.ainvoke(args)
            result_str = str(result)
            context.recorder.record_tool_call(tool_name=tool_name, tool_args=args, tool_output=result_str[:2000])
        except Exception as exc:
            result_str = json.dumps({"error": str(exc)}, ensure_ascii=False)
            context.recorder.record_tool_call(tool_name=tool_name, tool_args=args, error=str(exc))
        tool_messages.append(ToolMessage(content=result_str, tool_call_id=tool_call_id))

    return {"messages": tool_messages}


async def hitl_node(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Interrupt for missing input or write-tool approval, then continue."""

    context = get_runtime_context(config)
    last_message = state["messages"][-1]
    tool_calls = getattr(last_message, "tool_calls", []) or []
    tools_by_name = {
        tool.name: tool
        for tool in list(context.base_tools)
        + load_executor_tools(lambda: state)
        + context.registry.get_active_tools_by_names(state.get("active_mcp_tool_names", []))
    }
    hitl_call = next((item for item in tool_calls if item.get("name") == HITL_TOOL_NAME), None)
    if hitl_call is None:
        hitl_call = next((item for item in tool_calls if _is_write_tool(tools_by_name.get(item.get("name", "")))), None)
    if hitl_call is None:
        return {}

    tool_name = hitl_call.get("name", "")
    tool_args = hitl_call.get("args") or {}
    request = _build_human_request(tool_name, tool_args, str(hitl_call.get("id", "")))
    context.recorder.interrupt_task(reason=request.kind.value, plan=state.get("plan"))
    raw_response = await context.interaction.request_human(request)
    response = raw_response if isinstance(raw_response, HumanResponse) else HumanResponse(decision=HumanDecision.SUBMITTED, value=raw_response)
    if response.decision == HumanDecision.CANCELED:
        return {"final_answer": "Canceled by user."}

    if tool_name != HITL_TOOL_NAME and response.decision == HumanDecision.CONFIRMED:
        tool = tools_by_name.get(tool_name)
        result = await tool.ainvoke(tool_args) if tool is not None else {"error": f"tool not found: {tool_name}"}
        return {"messages": [ToolMessage(content=str(result), tool_call_id=hitl_call.get("id", ""))]}

    payload = {"decision": response.decision.value, "user_input": response.value}
    return {
        "messages": [
            ToolMessage(content=json.dumps(payload, ensure_ascii=False), tool_call_id=hitl_call.get("id", "")),
            HumanMessage(content=str(response.value or "")),
        ]
    }


def collect_results(state: AgentState) -> dict[str, Any]:
    """Collect terminal step results before final summarization."""

    plan = state.get("plan")
    return {
        "step_results": plan.collect_results() if plan is not None else {},
        "current_step_id": None,
    }


async def summarize_node(state: AgentState, config: dict[str, Any]) -> dict[str, Any]:
    """Create a final answer and finish the task."""

    context = get_runtime_context(config)
    step_results = state.get("step_results", {})
    final_answer = "\n".join(str(value) for value in step_results.values()) or "Done."
    context.recorder.finish_task(status="succeeded", final_answer=final_answer, plan=state.get("plan"))
    return {"final_answer": final_answer}


def route_after_planner(state: AgentState) -> str:
    if state.get("final_answer"):
        return "__end__"
    return "show_plan"


def route_after_show_plan(state: AgentState) -> str:
    if state.get("final_answer"):
        return "__end__"
    return "execute_agent"


def should_continue_execute(state: AgentState, config: dict[str, Any] | None = None) -> str:
    plan = state.get("plan")
    if plan is not None and plan.is_execution_finished():
        return "collect_results"

    last_message = state["messages"][-1]
    if not isinstance(last_message, AIMessage) or not getattr(last_message, "tool_calls", None):
        return "collect_results"

    context = get_runtime_context(config)
    tools_by_name = {
        tool.name: tool
        for tool in list(context.base_tools)
        + load_executor_tools(lambda: state)
        + context.registry.get_active_tools_by_names(state.get("active_mcp_tool_names", []))
    }
    for tool_call in last_message.tool_calls:
        tool_name = tool_call.get("name", "")
        if tool_name == HITL_TOOL_NAME or _is_write_tool(tools_by_name.get(tool_name)):
            return "hitl"
    return "execute_tools"


def route_after_hitl(state: AgentState) -> str:
    if state.get("final_answer"):
        return "__end__"
    return "execute_agent"


def _build_human_request(tool_name: str, args: dict[str, Any], tool_call_id: str) -> HumanRequest:
    if tool_name == HITL_TOOL_NAME:
        return HumanRequest(
            id=tool_call_id,
            kind=HumanRequestKind.INPUT,
            prompt=str(args.get("question") or "Please provide the missing information."),
            context=args,
            confirm_label="Submit",
        )
    return HumanRequest(
        id=tool_call_id,
        kind=HumanRequestKind.APPROVAL,
        prompt="Please confirm this write operation.",
        context={"tool_name": tool_name, "tool_args": args},
        confirm_label="Confirm",
        cancel_label="Cancel",
    )


def _is_write_tool(tool: Any) -> bool:
    if tool is None:
        return False
    args_schema = getattr(tool, "args_schema", None)
    if isinstance(args_schema, dict):
        return bool(args_schema.get("is_write_interface"))
    if hasattr(args_schema, "model_json_schema"):
        schema = args_schema.model_json_schema()
        return bool(isinstance(schema, dict) and schema.get("is_write_interface"))
    return False


def _merge_tool_names(existing: list[str] | None, new_names: list[str] | None) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for raw_name in list(existing or []) + list(new_names or []):
        name = str(raw_name or "").strip()
        if name and name not in seen:
            seen.add(name)
            merged.append(name)
    return merged
