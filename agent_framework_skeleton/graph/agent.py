"""LangGraph topology for the reusable agent skeleton."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from agent_framework_skeleton.graph.nodes import (
    collect_results,
    execute_agent_node,
    execute_tools_node,
    hitl_node,
    planner,
    preload_planned_skills,
    route_after_hitl,
    route_after_planner,
    route_after_show_plan,
    should_continue_execute,
    show_plan,
    skill_process,
    summarize_node,
    task_pre_process,
)
from agent_framework_skeleton.graph.state import AgentState


NODE_TASK_PRE_PROCESS = "task_pre_process"
NODE_SKILL_PROCESS = "skill_process"
NODE_PLANNER = "planner"
NODE_PRELOAD_PLANNED_SKILLS = "preload_planned_skills"
NODE_SHOW_PLAN = "show_plan"
NODE_EXECUTE_AGENT = "execute_agent"
NODE_EXECUTE_TOOLS = "execute_tools"
NODE_HITL = "hitl"
NODE_COLLECT_RESULTS = "collect_results"
NODE_SUMMARIZE = "summarize"
ROUTE_END = "__end__"


def build_agent_graph() -> StateGraph:
    """Build the plan-execute-HITL-output LangGraph topology."""

    graph = StateGraph(AgentState)

    graph.add_node(NODE_TASK_PRE_PROCESS, task_pre_process)
    graph.add_node(NODE_SKILL_PROCESS, skill_process)
    graph.add_node(NODE_PLANNER, planner)
    graph.add_node(NODE_PRELOAD_PLANNED_SKILLS, preload_planned_skills)
    graph.add_node(NODE_SHOW_PLAN, show_plan)
    graph.add_node(NODE_EXECUTE_AGENT, execute_agent_node)
    graph.add_node(NODE_EXECUTE_TOOLS, execute_tools_node)
    graph.add_node(NODE_HITL, hitl_node)
    graph.add_node(NODE_COLLECT_RESULTS, collect_results)
    graph.add_node(NODE_SUMMARIZE, summarize_node)

    graph.add_edge(START, NODE_TASK_PRE_PROCESS)
    graph.add_edge(NODE_TASK_PRE_PROCESS, NODE_SKILL_PROCESS)
    graph.add_edge(NODE_SKILL_PROCESS, NODE_PLANNER)
    graph.add_conditional_edges(NODE_PLANNER, route_after_planner, {
        "show_plan": NODE_PRELOAD_PLANNED_SKILLS,
        ROUTE_END: END,
    })
    graph.add_edge(NODE_PRELOAD_PLANNED_SKILLS, NODE_SHOW_PLAN)
    graph.add_conditional_edges(NODE_SHOW_PLAN, route_after_show_plan, {
        "execute_agent": NODE_EXECUTE_AGENT,
        ROUTE_END: END,
    })
    graph.add_conditional_edges(NODE_EXECUTE_AGENT, should_continue_execute, {
        "execute_tools": NODE_EXECUTE_TOOLS,
        "hitl": NODE_HITL,
        "collect_results": NODE_COLLECT_RESULTS,
    })
    graph.add_edge(NODE_EXECUTE_TOOLS, NODE_EXECUTE_AGENT)
    graph.add_conditional_edges(NODE_HITL, route_after_hitl, {
        "execute_agent": NODE_EXECUTE_AGENT,
        ROUTE_END: END,
    })
    graph.add_edge(NODE_COLLECT_RESULTS, NODE_SUMMARIZE)
    graph.add_edge(NODE_SUMMARIZE, END)

    return graph


def compile_agent(checkpointer: Any | None = None) -> Any:
    """Compile the graph with an optional LangGraph checkpointer."""

    return build_agent_graph().compile(checkpointer=checkpointer)
