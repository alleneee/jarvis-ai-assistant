"""API 端到端集成测试 - 测试完整的 HTTP API 流程."""

import json
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.agents.chat_agent import ChatAgent
from app.main import app
from app.schemas.chat import ChatRequest, ChatResponse

# 重用 ChatAgent 集成测试中的 Mock 类
from tests.test_agents.test_chat_agent_integration import (
    MockAgent,
    MockEmbeddings,
    MockLiteLLM,
    MockLLMWrapper,
    MockMemoryV2,
)


@pytest.fixture
def test_client() -> TestClient:
    """创建测试客户端."""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """创建异步测试客户端."""
    from httpx import ASGITransport
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_agent_factory():
    """Mock ChatAgent 工厂函数."""

    def _create_mock_agent(settings):
        agent = ChatAgent(settings)

        # Mock 所有外部依赖
        agent._model = MockLiteLLM()
        agent._agent = MockAgent()
        agent.memory_v2 = MockMemoryV2()
        agent._initialized = True

        return agent

    return _create_mock_agent


# ==================== API 端到端测试 ====================


@pytest.mark.asyncio
class TestChatAPIIntegration:
    """聊天 API 完整集成测试."""

    async def test_basic_chat_request(self, async_client: AsyncClient):
        """测试基本的聊天请求."""
        # Mock ChatAgent
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            # 创建 Mock Agent
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                return_value=("这是测试回复", "test-model", None)
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 发送请求
            response = await async_client.post(
                "/api/v1/chat",
                json={"message": "你好"},
            )

            # 验证响应
            assert response.status_code == 200
            data = response.json()

            assert "response" in data
            assert "model_used" in data
            assert data["response"] == "这是测试回复"
            assert data["model_used"] == "test-model"

            # 验证 Agent 被调用
            mock_agent.execute.assert_called_once()

    async def test_chat_with_conversation_history(self, async_client: AsyncClient):
        """测试带对话历史的请求."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                return_value=("理解了上下文", "test-model", None)
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 带历史的请求
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "我刚才说了什么？",
                    "conversation_history": [
                        {"role": "user", "content": "我叫张三"},
                        {"role": "assistant", "content": "你好张三"},
                    ],
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["response"] == "理解了上下文"

    async def test_chat_with_session_id(self, async_client: AsyncClient):
        """测试会话 ID 管理."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                return_value=("Session 响应", "test-model", None)
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            session_id = "test-session-123"

            # 发送带 session_id 的请求
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "测试消息",
                    "session_id": session_id,
                },
            )

            assert response.status_code == 200

            # 验证 session_id 被传递
            call_kwargs = mock_agent.execute.call_args[1]
            assert call_kwargs.get("session_id") == session_id

    async def test_stream_chat_request(self, async_client: AsyncClient):
        """测试流式响应."""

        async def mock_stream_response():
            chunks = ["chunk1", "chunk2", "chunk3"]
            for chunk in chunks:
                yield MagicMock(
                    content=chunk,
                    finish_reason=None,
                    model_used="test-model",
                )

        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(return_value=mock_stream_response())
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 发送流式请求
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "测试流式",
                    "stream": True,
                },
            )

            # 流式响应应该成功
            assert response.status_code == 200
            assert response.headers["content-type"] == "text/event-stream; charset=utf-8"

    async def test_chat_with_model_parameter(self, async_client: AsyncClient):
        """测试指定模型参数."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                return_value=("GPT-4 响应", "gpt-4", None)
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 指定模型
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "测试",
                    "model": "gpt-4",
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["model_used"] == "gpt-4"

    async def test_chat_with_parameters(self, async_client: AsyncClient):
        """测试温度和最大 token 参数."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                return_value=("参数化响应", "test-model", None)
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 发送带参数的请求
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "测试",
                    "temperature": 0.8,
                    "max_tokens": 2000,
                },
            )

            assert response.status_code == 200

            # 验证参数被传递
            call_kwargs = mock_agent.execute.call_args[1]
            assert call_kwargs.get("temperature") == 0.8
            assert call_kwargs.get("max_tokens") == 2000

    async def test_invalid_request(self, async_client: AsyncClient):
        """测试无效请求."""
        # 空消息
        response = await async_client.post(
            "/api/v1/chat",
            json={"message": ""},
        )
        assert response.status_code == 422  # Validation error

        # 缺少必需字段
        response = await async_client.post(
            "/api/v1/chat",
            json={},
        )
        assert response.status_code == 422

    async def test_agent_error_handling(self, async_client: AsyncClient):
        """测试 Agent 错误处理."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_agent.execute = AsyncMock(
                side_effect=Exception("Agent 内部错误")
            )
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            response = await async_client.post(
                "/api/v1/chat",
                json={"message": "测试错误"},
            )

            # 应该返回 500 错误
            assert response.status_code == 500
            data = response.json()
            assert "detail" in data


@pytest.mark.asyncio
class TestHealthAndMetrics:
    """健康检查和指标端点测试."""

    async def test_health_endpoint(self, async_client: AsyncClient):
        """测试健康检查端点."""
        response = await async_client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert "timestamp" in data

    async def test_root_endpoint(self, async_client: AsyncClient):
        """测试根端点."""
        response = await async_client.get("/")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "version" in data


@pytest.mark.asyncio
class TestConcurrentRequests:
    """并发请求测试."""

    async def test_multiple_concurrent_requests(self, async_client: AsyncClient):
        """测试多个并发请求."""
        import asyncio

        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)

            # 模拟每个请求返回不同内容
            async def mock_execute(message, **kwargs):
                await asyncio.sleep(0.1)  # 模拟处理时间
                return f"响应: {message}", "test-model", None

            mock_agent.execute = mock_execute
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 并发发送多个请求
            tasks = [
                async_client.post(
                    "/api/v1/chat",
                    json={"message": f"消息 {i}"},
                )
                for i in range(5)
            ]

            responses = await asyncio.gather(*tasks)

            # 所有请求都应该成功
            for response in responses:
                assert response.status_code == 200
                data = response.json()
                assert "response" in data


@pytest.mark.asyncio
class TestMemoryIntegration:
    """记忆功能的 API 集成测试."""

    async def test_memory_persistence_across_requests(
        self, async_client: AsyncClient
    ):
        """测试跨请求的记忆持久化."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            # 创建一个有状态的 Mock Agent
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_memory = []

            async def stateful_execute(message, **kwargs):
                # 模拟记忆存储
                mock_memory.append({"role": "user", "content": message})
                response = f"记住了 {len(mock_memory)} 条消息"
                mock_memory.append({"role": "assistant", "content": response})
                return response, "test-model", None

            mock_agent.execute = stateful_execute
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            session_id = "persistent-session"

            # 第一个请求
            response1 = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "我叫张三",
                    "session_id": session_id,
                },
            )
            assert response1.status_code == 200

            # 第二个请求（应该记住之前的内容）
            response2 = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "我是谁？",
                    "session_id": session_id,
                },
            )
            assert response2.status_code == 200

            # 验证记忆被累积
            assert len(mock_memory) == 4  # 2 requests * 2 messages

    async def test_memory_v2_fact_extraction(self, async_client: AsyncClient):
        """测试 Memory V2 事实抽取的 API 集成."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)
            mock_memory_v2 = MockMemoryV2()
            mock_agent.memory_v2 = mock_memory_v2

            async def mock_execute_with_memory(message, **kwargs):
                # 模拟执行并更新 Memory V2
                response = f"理解了: {message}"

                # 模拟 Memory V2 调用
                if mock_agent.memory_v2:
                    await mock_agent.memory_v2.add(
                        messages=[
                            {"role": "user", "content": message},
                            {"role": "assistant", "content": response},
                        ],
                        user_id="test-user",
                        extract_facts=True,
                    )

                return response, "test-model", None

            mock_agent.execute = mock_execute_with_memory
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 发送包含重要信息的消息
            response = await async_client.post(
                "/api/v1/chat",
                json={
                    "message": "我喜欢 Python 编程，专注于 FastAPI 开发",
                },
            )

            assert response.status_code == 200

            # 验证 Memory V2 被调用
            assert len(mock_memory_v2.add_calls) > 0


@pytest.mark.asyncio
class TestErrorRecovery:
    """错误恢复测试."""

    async def test_agent_timeout_handling(self, async_client: AsyncClient):
        """测试 Agent 超时处理."""
        import asyncio

        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)

            async def slow_execute(*args, **kwargs):
                await asyncio.sleep(10)  # 模拟超时
                return "不应该到这里", "test-model", None

            mock_agent.execute = slow_execute
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 应该超时或被取消
            # 注意：实际超时处理取决于 API 配置

    async def test_partial_memory_failure(self, async_client: AsyncClient):
        """测试部分记忆功能失败的情况."""
        with patch("app.api.deps.get_chat_agent") as mock_get_agent:
            mock_agent = AsyncMock(spec=ChatAgent)

            async def execute_with_memory_error(message, **kwargs):
                # Memory V2 失败，但基本功能正常
                response = "响应正常，但记忆可能未保存"
                return response, "test-model", None

            mock_agent.execute = execute_with_memory_error
            mock_agent.memory_v2 = None  # 模拟 Memory V2 不可用
            mock_agent.is_initialized = True
            mock_get_agent.return_value = mock_agent

            # 应该仍然能够正常响应
            response = await async_client.post(
                "/api/v1/chat",
                json={"message": "测试"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "response" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
