"""Embedding 模型封装."""

import logging
import os
from typing import Any

import litellm
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class LiteLLMEmbeddings:
    """
    LiteLLM Embedding 模型封装.

    提供统一的 embed() 接口，供 Memory V2 系统使用。
    """

    def __init__(
        self,
        model: str = "text-embedding-3-small",
        api_key: str | None = None,
        **kwargs: Any,
    ):
        """
        初始化 Embedding 模型.

        Args:
            model: Embedding 模型名称（如 text-embedding-3-small）
            api_key: API Key（可选，litellm 会自动从环境变量读取）
            **kwargs: 其他参数传递给 litellm
        """
        self.model = model
        self.api_key = api_key
        self.kwargs = kwargs

    async def embed(self, text: str) -> list[float]:
        """
        将文本转换为向量.

        Args:
            text: 输入文本

        Returns:
            向量表示（浮点数列表）

        Raises:
            Exception: 如果 embedding 失败
        """
        try:
            # 调用 litellm 的 embedding API
            response = await litellm.aembedding(
                model=self.model,
                input=text,
                api_key=self.api_key,
                **self.kwargs,
            )

            # 提取向量
            # litellm 返回格式: response.data[0]['embedding']
            if response and response.data and len(response.data) > 0:
                embedding = response.data[0]["embedding"]
                logger.debug(
                    f"Generated embedding for text: {text[:50]}... "
                    f"(dimension: {len(embedding)})"
                )
                return embedding
            else:
                raise ValueError("Empty embedding response from litellm")

        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        批量将文本转换为向量.

        Args:
            texts: 输入文本列表

        Returns:
            向量列表

        Raises:
            Exception: 如果 embedding 失败
        """
        try:
            # 调用 litellm 的 batch embedding API
            response = await litellm.aembedding(
                model=self.model,
                input=texts,
                api_key=self.api_key,
                **self.kwargs,
            )

            # 提取所有向量
            embeddings = [item["embedding"] for item in response.data]
            logger.debug(
                f"Generated {len(embeddings)} embeddings "
                f"(dimension: {len(embeddings[0]) if embeddings else 0})"
            )
            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {e}")
            raise


class DashScopeEmbeddings:
    """
    阿里云百炼 Embedding 模型封装.

    提供统一的 embed() 接口，供 Memory V2 系统使用。
    使用 OpenAI 兼容的 API 格式。
    """

    def __init__(
        self,
        model: str = "text-embedding-v4",
        api_key: str | None = None,
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        **kwargs: Any,
    ):
        """
        初始化百炼 Embedding 模型.

        Args:
            model: Embedding 模型名称（默认: text-embedding-v4）
            api_key: 百炼 API Key（或从 DASHSCOPE_API_KEY 环境变量读取）
            base_url: API 基础 URL（北京地域，新加坡使用 dashscope-intl.aliyuncs.com）
            **kwargs: 其他参数
        """
        self.model = model
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        self.base_url = base_url
        self.kwargs = kwargs

        if not self.api_key:
            raise ValueError(
                "百炼 API Key 未设置。请设置 DASHSCOPE_API_KEY 环境变量或传入 api_key 参数"
            )

        # 创建 OpenAI 客户端（百炼兼容 OpenAI API）
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

        logger.info(
            f"Initialized DashScope Embeddings: model={model}, base_url={base_url}"
        )

    async def embed(self, text: str) -> list[float]:
        """
        将文本转换为向量.

        Args:
            text: 输入文本

        Returns:
            向量表示（浮点数列表）

        Raises:
            Exception: 如果 embedding 失败
        """
        try:
            # 调用百炼的 embedding API（OpenAI 格式）
            response = await self.client.embeddings.create(
                model=self.model,
                input=text,
                **self.kwargs,
            )

            # 提取向量
            if response and response.data and len(response.data) > 0:
                embedding = response.data[0].embedding
                logger.debug(
                    f"Generated embedding for text: {text[:50]}... "
                    f"(dimension: {len(embedding)})"
                )
                return embedding
            else:
                raise ValueError("Empty embedding response from DashScope")

        except Exception as e:
            logger.error(f"Failed to generate embedding with DashScope: {e}")
            raise

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        批量将文本转换为向量.

        Args:
            texts: 输入文本列表

        Returns:
            向量列表

        Raises:
            Exception: 如果 embedding 失败
        """
        try:
            # 调用百炼的 batch embedding API
            response = await self.client.embeddings.create(
                model=self.model,
                input=texts,
                **self.kwargs,
            )

            # 提取所有向量
            embeddings = [item.embedding for item in response.data]
            logger.debug(
                f"Generated {len(embeddings)} embeddings with DashScope "
                f"(dimension: {len(embeddings[0]) if embeddings else 0})"
            )
            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings with DashScope: {e}")
            raise
