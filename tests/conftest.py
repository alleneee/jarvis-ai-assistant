"""pytest 配置和共享 fixtures."""

from unittest.mock import AsyncMock, Mock

import pytest

from app.config import Settings
from app.services.llm_service import LLMService


@pytest.fixture
def mock_settings() -> Settings:
    """创建 Mock 配置."""
    return Settings(
        app_name="Jarvis Test",
        debug=True,
        deepseek_api_key="test-key",
        default_model="deepseek/deepseek-chat",
        litellm_timeout=30,
        max_tokens=1000,
        temperature=0.7,
    )


@pytest.fixture
def mock_llm_service(mock_settings: Settings) -> Mock:
    """创建 Mock LLM 服务."""
    service = Mock(spec=LLMService)
    service.settings = mock_settings

    # Mock 非流式响应
    async def mock_chat_completion(*args, **kwargs):
        return (
            "这是一个测试回复",
            "deepseek/deepseek-chat",
            None,
        )

    service.chat_completion = AsyncMock(side_effect=mock_chat_completion)

    # Mock 流式响应
    async def mock_stream():
        from app.schemas.chat import StreamChunk

        chunks = ["这是", "一个", "测试", "回复"]
        for content in chunks:
            yield StreamChunk(
                content=content,
                finish_reason=None if content != chunks[-1] else "stop",
                model_used="deepseek/deepseek-chat",
            )

    service.chat_completion_stream = AsyncMock(return_value=mock_stream())

    return service


@pytest.fixture
async def mock_chat_agent(mock_settings: Settings, mock_llm_service: Mock):
    """创建 Mock 聊天 Agent."""
    from app.agents.chat_agent import ChatAgent

    agent = ChatAgent(mock_settings, mock_llm_service)
    await agent.initialize()

    yield agent

    await agent.cleanup()
