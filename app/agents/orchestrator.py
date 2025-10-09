"""Agent 编排器（未来扩展）."""

from app.agents.base import BaseAgent
from app.config import Settings


class AgentOrchestrator(BaseAgent):
    """Agent 编排器，负责协调多个 Agent."""

    def __init__(self, settings: Settings) -> None:
        """初始化编排器."""
        super().__init__(settings)
        # 未来可以在这里管理多个 Agent

    async def initialize(self) -> None:
        """初始化编排器."""
        self._initialized = True

    async def execute(self, *args, **kwargs):
        """执行编排任务（待实现）."""
        raise NotImplementedError("Orchestrator execute method not implemented yet")

    async def cleanup(self) -> None:
        """清理资源."""
        self._initialized = False
