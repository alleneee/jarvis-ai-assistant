"""LLM 服务测试."""

import pytest
from unittest.mock import AsyncMock, patch

from app.config import Settings
from app.core.exceptions import LLMServiceError
from app.schemas.chat import Message
from app.services.llm_service import LLMService


class TestLLMService:
    """LLM 服务测试类."""

    @pytest.fixture
    def llm_service(self, mock_settings: Settings) -> LLMService:
        """创建 LLM 服务实例."""
        return LLMService(mock_settings)

    def test_initialization(self, llm_service: LLMService, mock_settings: Settings):
        """测试服务初始化."""
        assert llm_service.settings == mock_settings
        assert llm_service.settings.default_model == "deepseek/deepseek-chat"

    def test_prepare_messages(self, llm_service: LLMService):
        """测试消息准备."""
        history = [
            Message(role="user", content="你好"),
            Message(role="assistant", content="你好！有什么可以帮你的吗？"),
        ]
        user_message = "今天天气怎么样？"

        messages = llm_service._prepare_messages(user_message, history)

        assert len(messages) == 3
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "你好"
        assert messages[1]["role"] == "assistant"
        assert messages[2]["role"] == "user"
        assert messages[2]["content"] == user_message

    def test_get_model_params(self, llm_service: LLMService, mock_settings: Settings):
        """测试模型参数获取."""
        params = llm_service._get_model_params(None, None, None)

        assert params["model"] == mock_settings.default_model
        assert params["temperature"] == mock_settings.temperature
        assert params["max_tokens"] == mock_settings.max_tokens
        assert params["timeout"] == mock_settings.litellm_timeout

    def test_get_model_params_override(self, llm_service: LLMService):
        """测试模型参数覆盖."""
        params = llm_service._get_model_params(
            model="gpt-4", temperature=0.5, max_tokens=2000
        )

        assert params["model"] == "gpt-4"
        assert params["temperature"] == 0.5
        assert params["max_tokens"] == 2000

    @pytest.mark.asyncio
    async def test_chat_completion_success(self, llm_service: LLMService):
        """测试聊天完成成功."""
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = "测试回复"
        mock_response.model = "deepseek/deepseek-chat"
        mock_response.usage = AsyncMock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30

        with patch("app.services.llm_service.acompletion", return_value=mock_response):
            response, model_used, usage = await llm_service.chat_completion(
                user_message="你好", history=[]
            )

            assert response == "测试回复"
            assert model_used == "deepseek/deepseek-chat"
            assert usage is not None
            assert usage.total_tokens == 30

    @pytest.mark.asyncio
    async def test_chat_completion_fallback(self, llm_service: LLMService):
        """测试模型 fallback 机制."""
        llm_service.settings.fallback_models = ["gpt-4o-mini"]

        call_count = 0

        async def mock_acompletion(*args, **kwargs):
            nonlocal call_count
            call_count += 1

            if call_count == 1:
                raise Exception("Primary model failed")

            mock_response = AsyncMock()
            mock_response.choices = [AsyncMock()]
            mock_response.choices[0].message.content = "Fallback 回复"
            mock_response.model = "gpt-4o-mini"
            mock_response.usage = None
            return mock_response

        with patch("app.services.llm_service.acompletion", side_effect=mock_acompletion):
            response, model_used, usage = await llm_service.chat_completion(
                user_message="你好", history=[]
            )

            assert call_count == 2
            assert response == "Fallback 回复"
            assert model_used == "gpt-4o-mini"

    @pytest.mark.asyncio
    async def test_chat_completion_all_models_fail(self, llm_service: LLMService):
        """测试所有模型都失败."""
        llm_service.settings.fallback_models = ["gpt-4o-mini"]

        async def mock_acompletion(*args, **kwargs):
            raise Exception("All models failed")

        with patch("app.services.llm_service.acompletion", side_effect=mock_acompletion):
            with pytest.raises(LLMServiceError) as exc_info:
                await llm_service.chat_completion(user_message="你好", history=[])

            assert "All models failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_stream_completion(self, llm_service: LLMService):
        """测试流式响应."""

        async def mock_stream_response():
            chunks = ["你", "好", "！"]
            for content in chunks:
                mock_chunk = AsyncMock()
                mock_chunk.choices = [AsyncMock()]
                mock_chunk.choices[0].delta.content = content
                mock_chunk.choices[0].finish_reason = (
                    None if content != chunks[-1] else "stop"
                )
                yield mock_chunk

        with patch(
            "app.services.llm_service.acompletion", return_value=mock_stream_response()
        ):
            chunks = []
            async for chunk in llm_service.chat_completion_stream(
                user_message="你好", history=[]
            ):
                chunks.append(chunk.content)

            assert chunks == ["你", "好", "！"]
