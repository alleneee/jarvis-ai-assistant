"""MCP 服务（未来扩展）."""

from app.config import Settings
from app.core.exceptions import MCPServiceError


class MCPService:
    """MCP (Model Context Protocol) 服务."""

    def __init__(self, settings: Settings) -> None:
        """初始化 MCP 服务."""
        self.settings = settings

    async def connect(self) -> None:
        """连接到 MCP 服务器."""
        # 未来实现 MCP 连接逻辑
        raise NotImplementedError("MCP connect method not implemented yet")

    async def disconnect(self) -> None:
        """断开 MCP 连接."""
        # 未来实现 MCP 断开逻辑
        raise NotImplementedError("MCP disconnect method not implemented yet")

    async def call_tool(self, tool_name: str, *args, **kwargs):
        """调用 MCP 工具."""
        # 未来实现 MCP 工具调用逻辑
        raise NotImplementedError("MCP call_tool method not implemented yet")
