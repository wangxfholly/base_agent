# Agent Framework Skeleton

This directory extracts the business-neutral shape of the original
`trade_base_agent` service. It keeps the reusable agent framework and removes
product-specific clients, prompts, permissions, account models, and Fornax/TCC
business configuration.

## Architecture

```text
FastAPI router
  -> protocol/runtime bootstrap
  -> LangGraph StateGraph
  -> planner
  -> skill/tool activation
  -> execute_agent bind_tools
  -> execute_tools or HITL
  -> collect_results
  -> summarize
  -> optional LangGraph checkpointer
```

## Kept Framework Concepts

- `AgentState`: serializable execution state carried by LangGraph.
- `Plan` / `PlanStep`: structured plan and step status model.
- `DynamicToolRegistry`: global candidate tool pool plus per-task active tool names.
- `runtime_context`: non-serializable runtime dependencies injected through config.
- `TaskRecorder`: recording port for DB or event-store implementations.
- `recording.models`: optional SQLAlchemy Thread → Task → Step → StepDetail tables.
- `InteractionPort`: protocol adapter boundary for AG-UI, CLI, or tests.
- HITL request/response models for input and approval.
- Optional LangGraph checkpointer injection.

## Removed Business Coupling

- Concrete account, wallet, platform, and scene semantics.
- Fornax/TCC skill configuration and account-auth filtering.
- ByteDance-specific RPC clients and generated Thrift IDLs.
- Production AG-UI event store, session store, and run manager.
- Product prompts and LLM shield policy.
- Concrete DAO/service implementations around the generic recording tables.

## Extension Points

Concrete products should provide:

- an LLM factory,
- MCP or local tools for `DynamicToolRegistry`,
- a real `TaskRecorder`,
- optional DAO/service code around `recording.models`,
- an `InteractionPort` implementation,
- a checkpointer such as Redis,
- planner and summarizer prompts,
- skill filtering and authorization policy.

The skeleton intentionally avoids hidden globals. Runtime clients and mutable
per-request dependencies are passed through `AgentRuntimeContext`, while
serializable execution data remains in `AgentState`.
