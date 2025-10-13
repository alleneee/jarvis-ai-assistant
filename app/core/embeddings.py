"""Embedding 模型封装."""

import logging
import os
from pathlib import Path
from typing import Any

import litellm
import torch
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
                    f"Generated embedding for text: {text[:50]}... (dimension: {len(embedding)})"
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

        logger.info(f"Initialized DashScope Embeddings: model={model}, base_url={base_url}")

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
                    f"Generated embedding for text: {text[:50]}... (dimension: {len(embedding)})"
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


class LocalBGEEmbeddings:
    """
    本地 BGE Embedding 模型封装 (基于 FlagEmbedding 官方库).

    使用 FlagEmbedding 提供的 FlagModel,性能更优,支持更多特性。
    支持 CPU、CUDA GPU 和 Apple Silicon MPS 推理。

    设备自动选择优先级: CUDA > MPS > CPU
    - CUDA: NVIDIA GPU 加速
    - MPS: Apple Silicon (M1/M2/M3) GPU 加速
    - CPU: 通用 CPU 推理

    参考文档:
    - https://github.com/FlagOpen/FlagEmbedding
    - https://www.modelscope.cn/models/BAAI/bge-base-zh-v1.5
    """

    def __init__(
        self,
        model_path: str | Path = "models/bge",
        device: str | None = None,
        normalize_embeddings: bool = True,
        use_fp16: bool = False,
        query_instruction_for_retrieval: str | None = None,
        **kwargs: Any,
    ):
        """
        初始化本地 BGE Embedding 模型.

        Args:
            model_path: 模型文件路径 (默认: models/bge)
            device: 推理设备 (None=自动选择, 'cpu', 'cuda:0', 'mps')
                   自动选择优先级: CUDA > MPS > CPU
            normalize_embeddings: 是否归一化向量 (默认: True, 推荐用于余弦相似度)
            use_fp16: 是否使用 FP16 加速推理 (GPU/MPS 支持, 默认: False)
            query_instruction_for_retrieval: 检索查询的指令前缀 (可选)
            **kwargs: 传递给 FlagModel 的其他参数
        """
        self.model_path = str(Path(model_path).resolve())
        self.normalize_embeddings = normalize_embeddings
        self.use_fp16 = use_fp16
        self.query_instruction = query_instruction_for_retrieval
        self.kwargs = kwargs

        # 自动选择设备 (优先级: CUDA > MPS > CPU)
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif torch.backends.mps.is_available():
                self.device = "mps"
                logger.info("MPS (Apple Silicon GPU) detected, using MPS acceleration")
            else:
                self.device = "cpu"
        else:
            self.device = device

        # FP16 支持检查
        if self.use_fp16:
            if self.device == "cpu":
                logger.warning("FP16 only works on GPU/MPS, falling back to FP32 on CPU")
                self.use_fp16 = False
            elif self.device == "mps":
                logger.info("MPS supports FP16, enabling FP16 acceleration")
            elif self.device.startswith("cuda"):
                logger.info("CUDA GPU detected, enabling FP16 acceleration")

        logger.info(
            f"Initializing LocalBGE with FlagModel: model_path={self.model_path}, "
            f"device={self.device}, normalize={normalize_embeddings}, fp16={self.use_fp16}"
        )

        # 验证模型路径
        if not Path(self.model_path).exists():
            raise FileNotFoundError(
                f"BGE model not found at {self.model_path}. "
                f"Please download from ModelScope or HuggingFace."
            )

        # 加载 FlagModel (官方推荐方式)
        try:
            # 延迟导入 FlagEmbedding
            from FlagEmbedding import FlagModel

            self.model = FlagModel(
                self.model_path,
                query_instruction_for_retrieval=self.query_instruction,
                use_fp16=self.use_fp16,
                devices=self.device,  # FlagModel 使用 devices 参数
                **kwargs,
            )
            logger.info("Successfully loaded BGE model with FlagModel")

        except ImportError:
            logger.error("FlagEmbedding not installed. Install with: pip install FlagEmbedding")
            raise
        except Exception as e:
            logger.error(f"Failed to load BGE model: {e}")
            raise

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
            # 生成向量 (同步方法,在线程池中运行以保持异步)
            import asyncio

            loop = asyncio.get_event_loop()
            embedding = await loop.run_in_executor(
                None,
                self._encode_single,
                text,
            )

            logger.debug(
                f"Generated embedding for text: {text[:50]}... (dimension: {len(embedding)})"
            )
            return embedding.tolist()

        except Exception as e:
            logger.error(f"Failed to generate embedding with LocalBGE: {e}")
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
            # 批量生成向量
            import asyncio

            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None,
                self._encode_batch,
                texts,
            )

            logger.debug(
                f"Generated {len(embeddings)} embeddings with LocalBGE "
                f"(dimension: {len(embeddings[0]) if len(embeddings) > 0 else 0})"
            )
            return [emb.tolist() for emb in embeddings]

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings with LocalBGE: {e}")
            raise

    def _encode_single(self, text: str):
        """
        同步单个文本编码 (内部方法).

        FlagModel.encode 自动处理归一化和设备管理。
        """
        # FlagModel 的 encode 方法已经内置了归一化选项
        # 返回 numpy array
        result = self.model.encode(
            text,
            batch_size=1,
            convert_to_numpy=True,
        )
        return result

    def _encode_batch(self, texts: list[str]):
        """
        同步批量文本编码 (内部方法).

        FlagModel 自动优化批处理性能。
        """
        result = self.model.encode(
            texts,
            batch_size=32,  # 批量大小可调整
            convert_to_numpy=True,
        )
        return result


def get_embedding_model():
    """
    根据配置获取 Embedding 模型实例.

    Returns:
        Embedding 模型实例 (LiteLLMEmbeddings, DashScopeEmbeddings, 或 LocalBGEEmbeddings)

    Raises:
        ValueError: 如果 embedding_type 配置无效
    """
    from app.config import get_settings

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
