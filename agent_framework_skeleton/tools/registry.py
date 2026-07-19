"""Dynamic tool registry with pool/active separation."""

from __future__ import annotations

import logging
import threading

from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)


class DynamicToolRegistry:
    """Registry for candidate tools and per-task active tool lookup.

    The pool can be process-wide and reusable. The graph state stores active
    tool names, so bind-time selection can remain scoped to the current task.
    """

    def __init__(self, tools: list[BaseTool] | None = None) -> None:
        self._tool_pool: dict[str, BaseTool] = {}
        self._active_tools: dict[str, BaseTool] = {}
        self._lock = threading.RLock()
        if tools:
            self.add_tools_to_pool(tools)

    def add_tools_to_pool(self, tools: list[BaseTool]) -> None:
        with self._lock:
            for tool in tools:
                self._tool_pool[tool.name] = tool
        logger.info("工具加入候选池 count=%s", len(tools))

    def register_tools(self, tool_names: list[str]) -> list[str]:
        """Activate named tools from the pool and return newly active names."""

        newly_registered: list[str] = []
        with self._lock:
            for raw_name in tool_names:
                name = str(raw_name or "").strip()
                if not name or name in self._active_tools:
                    continue
                tool = self._tool_pool.get(name)
                if tool is None:
                    logger.warning("候选工具不存在 tool_name=%s", name)
                    continue
                self._active_tools[name] = tool
                newly_registered.append(name)
        return newly_registered

    def reset_active_tools(self) -> None:
        with self._lock:
            self._active_tools.clear()

    def get_tool(self, name: str) -> BaseTool | None:
        with self._lock:
            return self._active_tools.get(name) or self._tool_pool.get(name)

    def get_active_tools_by_names(self, tool_names: list[str]) -> list[BaseTool]:
        tools: list[BaseTool] = []
        with self._lock:
            for raw_name in tool_names:
                name = str(raw_name or "").strip()
                tool = self._active_tools.get(name) or self._tool_pool.get(name)
                if tool is not None:
                    tools.append(tool)
        return tools

    def get_pool_tool_names(self) -> list[str]:
        with self._lock:
            return list(self._tool_pool.keys())
