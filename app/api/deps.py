"""API 依赖注入模块."""

import logging
from collections.abc import AsyncIterator

from app.agents.chat_agent import ChatAgent
from app.config import get_settings

logger = logging.getLogger(__name__)


async def get_chat_agent() -> AsyncIterator[ChatAgent]:
    """
    获取聊天 Agent 实例（每个请求创建新实例）.

    Yields:
        初始化后的聊天 Agent
    """
    settings = get_settings()

    # ChatAgent 现在直接使用 Agno + LiteLLM，不再需要 LLMService
    agent = ChatAgent(settings)
    await agent.initialize()

    try:
        yield agent
    finally:
        await agent.cleanup()
