"""Agent 基类定义."""

from abc import ABC, abstractmethod
from typing import Any

from app.config import Settings


class BaseAgent(ABC):
    """Agent 抽象基类."""

    def __init__(self, settings: Settings) -> None:
        """初始化 Agent."""
        self.settings = settings
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """
        初始化 Agent.

        子类必须实现此方法来设置 Agent 所需的资源和配置。
        """
        pass

    @abstractmethod
    async def execute(self, *args: Any, **kwargs: Any) -> Any:
        """
        执行 Agent 任务.

        Args:
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            执行结果

        子类必须实现此方法来定义 Agent 的核心行为。
        """
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """
        清理 Agent 资源.

        子类必须实现此方法来释放资源和关闭连接。
        """
        pass

    async def __aenter__(self) -> "BaseAgent":
        """异步上下文管理器入口."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """异步上下文管理器退出."""
        await self.cleanup()

    @property
    def is_initialized(self) -> bool:
        """检查 Agent 是否已初始化."""
        return self._initialized
