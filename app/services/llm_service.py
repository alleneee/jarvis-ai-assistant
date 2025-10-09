"""LLM 服务层，封装 LiteLLM 调用."""

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

import litellm
from litellm import acompletion

from app.config import Settings
from app.core.exceptions import (
    LLMAPIError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)
from app.schemas.chat import Message, StreamChunk, UsageInfo

logger = logging.getLogger(__name__)


class LLMService:
    """LLM 服务类，负责与 LLM 提供商交互."""

    def __init__(self, settings: Settings) -> None:
        """初始化 LLM 服务."""
        self.settings = settings
        self._configure_litellm()
        self._setup_api_keys()

    def _configure_litellm(self) -> None:
        """配置 LiteLLM 全局设置."""
        litellm.drop_params = self.settings.litellm_drop_params
        litellm.set_verbose = self.settings.debug
        if self.settings.litellm_log:
            litellm.set_verbose = True

    def _setup_api_keys(self) -> None:
        """设置各提供商的 API Keys."""
        import os

        if self.settings.deepseek_api_key:
            os.environ["DEEPSEEK_API_KEY"] = self.settings.deepseek_api_key
        if self.settings.openai_api_key:
            os.environ["OPENAI_API_KEY"] = self.settings.openai_api_key
        if self.settings.anthropic_api_key:
            os.environ["ANTHROPIC_API_KEY"] = self.settings.anthropic_api_key

    def _prepare_messages(
        self, user_message: str, history: list[Message]
    ) -> list[dict[str, str]]:
        """准备消息列表."""
        messages = [{"role": msg.role, "content": msg.content} for msg in history]
        messages.append({"role": "user", "content": user_message})
        return messages

    def _get_model_params(
        self,
        model: str | None,
        temperature: float | None,
        max_tokens: int | None,
    ) -> dict[str, Any]:
        """获取模型参数."""
        return {
            "model": model or self.settings.default_model,
            "temperature": temperature
            if temperature is not None
            else self.settings.temperature,
            "max_tokens": max_tokens or self.settings.max_tokens,
            "timeout": self.settings.litellm_timeout,
        }

    async def chat_completion(
        self,
        user_message: str,
        history: list[Message],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, str, UsageInfo | None]:
        """
        非流式聊天完成.

        Returns:
            (回复内容, 使用的模型, 使用信息)
        """
        messages = self._prepare_messages(user_message, history)
        params = self._get_model_params(model, temperature, max_tokens)

        try:
            response = await self._call_with_fallback(messages, params)
            return self._extract_response(response)
        except Exception as e:
            logger.error(f"Chat completion failed: {e}")
            raise self._handle_error(e)

    async def chat_completion_stream(
        self,
        user_message: str,
        history: list[Message],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """流式聊天完成."""
        messages = self._prepare_messages(user_message, history)
        params = self._get_model_params(model, temperature, max_tokens)
        params["stream"] = True

        try:
            async for chunk in self._stream_with_fallback(messages, params):
                yield chunk
        except Exception as e:
            logger.error(f"Stream completion failed: {e}")
            raise self._handle_error(e)

    async def _call_with_fallback(
        self, messages: list[dict[str, str]], params: dict[str, Any]
    ) -> Any:
        """调用 LLM，支持 fallback."""
        models_to_try = [params["model"]] + self.settings.fallback_models
        last_error = None

        for model_name in models_to_try:
            try:
                params["model"] = model_name
                logger.info(f"Trying model: {model_name}")
                response = await acompletion(messages=messages, **params)
                logger.info(f"Successfully used model: {model_name}")
                return response
            except Exception as e:
                logger.warning(f"Model {model_name} failed: {e}")
                last_error = e
                continue

        error_msg = f"All models failed. Last error: {last_error}"
        raise LLMServiceError(error_msg)

    async def _stream_with_fallback(
        self, messages: list[dict[str, str]], params: dict[str, Any]
    ) -> AsyncIterator[StreamChunk]:
        """流式调用 LLM，支持 fallback."""
        models_to_try = [params["model"]] + self.settings.fallback_models

        for model_name in models_to_try:
            try:
                params["model"] = model_name
                logger.info(f"Trying stream model: {model_name}")
                response = await acompletion(messages=messages, **params)

                async for chunk in response:
                    delta = chunk.choices[0].delta
                    content = getattr(delta, "content", None) or ""
                    finish_reason = chunk.choices[0].finish_reason

                    if content:
                        yield StreamChunk(
                            content=content,
                            finish_reason=finish_reason,
                            model_used=model_name,
                        )
                logger.info(f"Stream completed with model: {model_name}")
                return
            except Exception as e:
                logger.warning(f"Stream model {model_name} failed: {e}")
                continue

        raise LLMServiceError("All stream models failed")

    def _extract_response(self, response: Any) -> tuple[str, str, UsageInfo | None]:
        """提取响应内容."""
        content = response.choices[0].message.content
        model_used = response.model
        usage = None

        if hasattr(response, "usage") and response.usage:
            usage = UsageInfo(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                total_tokens=response.usage.total_tokens,
            )

        return content, model_used, usage

    def _handle_error(self, error: Exception) -> LLMServiceError:
        """统一错误处理."""
        if isinstance(error, asyncio.TimeoutError):
            return LLMTimeoutError("LLM 请求超时")

        error_msg = str(error).lower()
        if "rate limit" in error_msg or "429" in error_msg:
            return LLMRateLimitError("API 速率限制")

        if "401" in error_msg or "unauthorized" in error_msg:
            return LLMAPIError("API 认证失败", status_code=401)

        if "403" in error_msg or "forbidden" in error_msg:
            return LLMAPIError("API 访问被拒绝", status_code=403)

        if isinstance(error, LLMServiceError):
            return error

        return LLMServiceError(f"LLM 服务错误: {error}")
