"""LLM 客户端封装，用于 Memory V2 系统."""

import json
import logging
from typing import Any

import litellm
from agno.models.litellm import LiteLLM

logger = logging.getLogger(__name__)


class AgnoLLMWrapper:
    """
    Agno LiteLLM 封装，提供 Memory V2 所需的接口.

    Memory V2 的 LLMFactExtractor 需要一个实现 generate_response() 方法的客户端。
    """

    def __init__(self, model: LiteLLM):
        """
        初始化 LLM 封装.

        Args:
            model: Agno 的 LiteLLM 模型实例
        """
        self.model = model

    async def generate_response(
        self,
        messages: list[dict[str, str]],
        response_format: dict[str, Any] | None = None,
    ) -> str:
        """
        生成响应.

        Args:
            messages: 对话消息列表
            response_format: 响应格式（如 {"type": "json_object"}）

        Returns:
            LLM 响应内容（字符串）
        """
        try:
            # 准备参数
            kwargs = {
                "model": self.model.id,  # 使用 Agno LiteLLM 模型的 ID
                "messages": messages,
            }
            if response_format:
                kwargs["response_format"] = response_format

            # 直接使用 litellm.acompletion API
            response = await litellm.acompletion(**kwargs)

            # 提取内容（litellm 标准响应格式）
            content = response.choices[0].message.content

            logger.debug(f"Generated response: {content[:100]}...")
            return content

        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            # 返回一个安全的默认值
            return json.dumps({"facts": []}, ensure_ascii=False)
