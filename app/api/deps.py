"""API 依赖注入模块."""

import logging
from collections.abc import AsyncIterator

from app.agents.chat_agent import ChatAgent
from app.config import get_settings
from app.core.embeddings import DashScopeEmbeddings, LiteLLMEmbeddings, LocalBGEEmbeddings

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


def get_embedding_model():
    """
    根据配置获取 Embedding 模型实例.

    Returns:
        Embedding 模型实例 (LiteLLMEmbeddings, DashScopeEmbeddings, 或 LocalBGEEmbeddings)

    Raises:
        ValueError: 如果 embedding_type 配置无效
    """
    settings = get_settings()
    memory_config = settings.memory_v2_config

    embedding_type = memory_config.embedding_type.lower()

    if embedding_type == "local":
        # 使用本地 BGE 模型
        logger.info(
            f"Using LocalBGE embeddings: path={memory_config.bge_model_path}, "
            f"device={memory_config.bge_device}"
        )
        return LocalBGEEmbeddings(
            model_path=memory_config.bge_model_path,
            device=memory_config.bge_device,
            normalize_embeddings=memory_config.bge_normalize,
        )

    elif embedding_type == "api":
        # 优先使用百炼,如果未配置则使用 LiteLLM
        if settings.dashscope_api_key:
            logger.info(f"Using DashScope embeddings: model={settings.dashscope_embedding_model}")
            return DashScopeEmbeddings(
                model=settings.dashscope_embedding_model,
                api_key=settings.dashscope_api_key,
                base_url=settings.dashscope_base_url,
            )
        else:
            logger.info(f"Using LiteLLM embeddings: model={memory_config.embedding_model}")
            return LiteLLMEmbeddings(
                model=memory_config.embedding_model,
            )

    else:
        raise ValueError(f"Invalid embedding_type: {embedding_type}. Must be 'api' or 'local'")
