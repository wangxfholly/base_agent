"""Business-neutral Agent framework skeleton.

This package extracts the reusable shape of the production agent:
FastAPI entrypoints, protocol adapters, a LangGraph plan/execute graph,
dynamic tool activation, HITL boundaries, checkpoint wiring, and recording
interfaces.
"""

__all__ = [
    "api",
    "graph",
    "interaction",
    "recording",
    "runtime",
    "tools",
]
