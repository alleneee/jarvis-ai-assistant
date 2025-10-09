"""自定义异常类模块."""

from typing import Any


class JarvisBaseException(Exception):
    """Jarvis 基础异常类."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        """初始化异常."""
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ConfigurationError(JarvisBaseException):
    """配置错误."""

    pass


class LLMServiceError(JarvisBaseException):
    """LLM 服务错误."""

    pass


class LLMAPIError(LLMServiceError):
    """LLM API 调用错误."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        provider: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """初始化 API 错误."""
        self.status_code = status_code
        self.provider = provider
        error_details = details or {}
        if status_code:
            error_details["status_code"] = status_code
        if provider:
            error_details["provider"] = provider
        super().__init__(message, error_details)


class LLMTimeoutError(LLMServiceError):
    """LLM 请求超时错误."""

    pass


class LLMRateLimitError(LLMServiceError):
    """LLM 速率限制错误."""

    def __init__(
        self,
        message: str,
        retry_after: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """初始化速率限制错误."""
        self.retry_after = retry_after
        error_details = details or {}
        if retry_after:
            error_details["retry_after"] = retry_after
        super().__init__(message, error_details)


class AgentError(JarvisBaseException):
    """Agent 错误."""

    pass


class AgentExecutionError(AgentError):
    """Agent 执行错误."""

    pass


class AgentTimeoutError(AgentError):
    """Agent 超时错误."""

    pass


class AgentValidationError(AgentError):
    """Agent 验证错误."""

    pass


class MCPServiceError(JarvisBaseException):
    """MCP 服务错误."""

    pass


class MCPConnectionError(MCPServiceError):
    """MCP 连接错误."""

    pass


class MCPToolError(MCPServiceError):
    """MCP 工具调用错误."""

    pass
