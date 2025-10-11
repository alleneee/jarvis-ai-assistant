"""聊天相关的数据模型."""

from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    """消息模型."""

    role: Literal["system", "user", "assistant"] = Field(..., description="消息角色")
    content: str = Field(..., min_length=1, description="消息内容")


class ChatRequest(BaseModel):
    """聊天请求模型."""

    message: str = Field(..., min_length=1, max_length=10000, description="用户消息")
    model: str | None = Field(default=None, description="指定使用的模型")
    session_id: str | None = Field(default=None, description="会话 ID，用于跨请求持久对话")
    stream: bool = Field(default=False, description="是否使用流式响应")
    temperature: float | None = Field(default=None, ge=0.0, le=2.0, description="温度参数（可选）")
    max_tokens: int | None = Field(default=None, ge=1, description="最大 token 数（可选）")
    conversation_history: list[Message] = Field(default_factory=list, description="对话历史")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "你好，请介绍一下你自己",
                    "model": "deepseek/deepseek-chat",
                    "session_id": "user-123",
                    "stream": False,
                    "temperature": 0.7,
                }
            ]
        }
    }


class UsageInfo(BaseModel):
    """Token 使用信息."""

    prompt_tokens: int = Field(..., ge=0, description="提示词 token 数")
    completion_tokens: int = Field(..., ge=0, description="完成 token 数")
    total_tokens: int = Field(..., ge=0, description="总 token 数")


class ChatResponse(BaseModel):
    """聊天响应模型."""

    response: str = Field(..., description="AI 回复内容")
    model_used: str = Field(..., description="实际使用的模型")
    usage: UsageInfo | None = Field(default=None, description="Token 使用信息")
    finish_reason: str | None = Field(default=None, description="结束原因")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "response": "你好！我是 Jarvis，一个基于 AI 的智能助手...",
                    "model_used": "deepseek/deepseek-chat",
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 50,
                        "total_tokens": 60,
                    },
                    "finish_reason": "stop",
                }
            ]
        }
    }


class StreamChunk(BaseModel):
    """流式响应的数据块."""

    content: str = Field(..., description="内容片段")
    finish_reason: str | None = Field(default=None, description="结束原因")
    model_used: str = Field(..., description="使用的模型")


class ErrorResponse(BaseModel):
    """错误响应模型."""

    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    details: dict[str, str] | None = Field(default=None, description="错误详情")
    request_id: str | None = Field(default=None, description="请求 ID")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "LLMAPIError",
                    "message": "API 调用失败: 无效的 API Key",
                    "details": {"provider": "deepseek", "status_code": "401"},
                }
            ]
        }
    }
