"""ChatAgent 集成测试 - 包含 Memory V2 和完整对话流程."""

import asyncio
import logging
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from app.agents.chat_agent import ChatAgent
from app.agents.memory_v2.models import (
    ExtractedFact,
    LongTermMemory,
    MemoryAction,
    MemoryAddResult,
    Message,
)
from app.config import Settings
from app.core.exceptions import AgentExecutionError
from app.schemas.chat import UsageInfo

logger = logging.getLogger(__name__)


# ==================== Mock Classes ====================


class MockLLMWrapper:
    """Mock LLM 封装用于测试."""

    def __init__(self):
        self.call_count = 0

    async def generate_response(
        self,
        messages: list[dict[str, str]],
        response_format: dict | None = None,
    ) -> str:
        """模拟 LLM 响应."""
        self.call_count += 1

        # 模拟事实抽取
        if any("提取" in msg.get("content", "") for msg in messages):
            return """{
                "facts": [
                    {
                        "text": "用户喜欢 Python 编程",
                        "confidence": 0.95,
                        "category": "preference"
                    }
                ]
            }"""

        # 模拟记忆决策
        if any("决定" in msg.get("content", "") for msg in messages):
            return """{
                "type": "ADD",
                "text": "用户喜欢 Python",
                "reason": "新增用户偏好信息"
            }"""

        return "{}"


class MockEmbeddings:
    """Mock Embedding 模型."""

    async def embed(self, text: str) -> list[float]:
        """返回固定维度的模拟向量."""
        return [0.1] * 1536


class MockLiteLLM:
    """Mock LiteLLM 模型."""

    def __init__(self, model_id: str = "test-model"):
        self.id = model_id
        self.temperature = 0.7
        self.max_tokens = 1000


class MockRunOutput:
    """Mock Agno RunOutput."""

    def __init__(self, content: str, metrics: dict | None = None):
        self.content = content
        self.metrics = metrics or {
            "input_tokens": 10,
            "output_tokens": 20,
            "total_tokens": 30,
        }


class MockAgent:
    """Mock Agno Agent."""

    def __init__(self):
        self.model = None
        self.call_count = 0

    def arun(self, messages, **kwargs):
        """模拟 Agent 运行 (返回协程或异步生成器)."""
        self.call_count += 1

        # 如果是流式，返回异步生成器函数
        if kwargs.get("stream"):
            async def stream_gen():
                chunks = ["这是", "流式", "响应"]
                for chunk in chunks:
                    yield MockRunOutput(content=chunk)
                    await asyncio.sleep(0.01)
            return stream_gen()

        # 非流式响应 - 返回协程
        async def run_async():
            user_content = messages[-1].get("content", "")
            response = f"这是对 '{user_content[:20]}...' 的回复"
            return MockRunOutput(
                content=response,
                metrics=MagicMock(input_tokens=10, output_tokens=20, total_tokens=30),
            )

        return run_async()


class MockMemoryV2:
    """Mock MemoryManager for testing."""

    def __init__(self):
        self.initialized = False
        self.add_calls = []
        self.search_calls = []

    async def initialize(self):
        """模拟初始化."""
        self.initialized = True

    async def add(
        self,
        messages: list[dict],
        user_id: str,
        agent_id: str | None = None,
        session_id: str | None = None,
        extract_facts: bool = True,
    ) -> MemoryAddResult:
        """模拟添加记忆."""
        self.add_calls.append(
            {"messages": messages, "user_id": user_id, "extract_facts": extract_facts}
        )

        result = MemoryAddResult()
        result.short_term_added = len(messages)

        if extract_facts:
            result.facts_extracted = ["用户喜欢 Python"]
            result.long_term_results = [
                {
                    "id": "test-id-1",
                    "text": "用户喜欢 Python",
                    "event": "ADD",
                    "reason": "新增信息",
                }
            ]

        return result

    async def search(
        self,
        query: str,
        user_id: str,
        memory_type: str = "long_term",
        limit: int = 10,
        threshold: float = 0.7,
    ) -> list[LongTermMemory]:
        """模拟搜索记忆."""
        import uuid as uuid_lib

        self.search_calls.append(
            {"query": query, "user_id": user_id, "memory_type": memory_type}
        )

        # 返回模拟的长期记忆 - 使用有效的 UUID
        return [
            LongTermMemory(
                id=uuid_lib.uuid4(),
                user_id=user_id,
                memory_text="用户喜欢 Python 编程",
                embedding=[0.1] * 1536,
                score=0.95,
            )
        ]

    async def cleanup(self):
        """模拟清理."""
        self.initialized = False


# ==================== Fixtures ====================


@pytest.fixture
def test_settings() -> Settings:
    """创建测试配置."""
    return Settings(
        deepseek_api_key="test-api-key",
        default_model="deepseek/deepseek-chat",
        temperature=0.7,
        max_tokens=1000,
    )


@pytest.fixture
async def mock_chat_agent(test_settings: Settings):
    """创建带 Mock 的 ChatAgent."""
    agent = ChatAgent(test_settings)

    # Mock LiteLLM
    with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
        # Mock Agno Agent
        with patch("app.agents.chat_agent.Agent", return_value=MockAgent()):
            # Mock Memory V2
            agent.memory_v2 = MockMemoryV2()
            await agent.memory_v2.initialize()

            # 初始化 agent
            agent._model = MockLiteLLM()
            agent._agent = MockAgent()
            agent._initialized = True

            yield agent

            # 清理
            await agent.cleanup()


@pytest.fixture
async def initialized_agent(test_settings: Settings):
    """创建完全初始化的 Agent（用于完整集成测试）."""
    agent = ChatAgent(test_settings)

    # Mock 外部依赖
    with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
        with patch("app.agents.chat_agent.Agent", return_value=MockAgent()):
            # Mock Embedding 模型
            with patch.object(agent, "_create_embedding_model", return_value=MockEmbeddings()):
                # Mock LLM Wrapper
                with patch(
                    "app.agents.chat_agent.AgnoLLMWrapper", return_value=MockLLMWrapper()
                ):
                    # Mock Memory V2
                    agent.memory_v2 = MockMemoryV2()

                    # 初始化
                    await agent.initialize()

                    yield agent

                    # 清理
                    await agent.cleanup()


# ==================== 集成测试 ====================


@pytest.mark.asyncio
class TestChatAgentIntegration:
    """ChatAgent 完整集成测试."""

    async def test_complete_chat_flow(self, mock_chat_agent: ChatAgent):
        """测试完整的对话流程."""
        agent = mock_chat_agent

        # 第一轮对话
        response1, model1, usage1 = await agent.execute("你好")

        assert response1 is not None
        assert "回复" in response1
        assert model1 == "test-model"
        assert usage1 is not None
        assert usage1.total_tokens == 30

        # 验证历史记录
        history = await agent.get_history()
        assert len(history) == 2  # user + assistant
        assert history[0].role == "user"
        assert history[0].content == "你好"
        assert history[1].role == "assistant"

        # 第二轮对话（应该包含历史）
        response2, model2, usage2 = await agent.execute("我喜欢 Python")

        assert response2 is not None
        history2 = await agent.get_history()
        assert len(history2) == 4  # 2 rounds * 2 messages

    async def test_memory_v2_integration(self, mock_chat_agent: ChatAgent):
        """测试 Memory V2 集成."""
        agent = mock_chat_agent
        mock_memory = agent.memory_v2

        # 执行对话
        await agent.execute("我喜欢 Python 编程")

        # 验证 Memory V2 被调用
        assert len(mock_memory.add_calls) == 1
        add_call = mock_memory.add_calls[0]

        assert add_call["extract_facts"] is True
        assert len(add_call["messages"]) == 2  # user + assistant

    async def test_session_management(self, mock_chat_agent: ChatAgent):
        """测试会话管理."""
        agent = mock_chat_agent

        # 使用不同的 session_id
        session1 = "session-1"
        session2 = "session-2"

        # Session 1 对话
        await agent.execute("Session 1 消息", session_id=session1)
        history1 = await agent.get_history()
        assert len(history1) == 2

        # Session 2 对话
        await agent.execute("Session 2 消息", session_id=session2)
        history2 = await agent.get_history()

        # Session 2 应该只有自己的历史
        assert len(history2) == 2
        assert history2[0].content == "Session 2 消息"

    async def test_stream_execution(self, mock_chat_agent: ChatAgent):
        """测试流式响应."""
        agent = mock_chat_agent

        # 执行流式请求，返回的是异步生成器
        stream_gen = await agent.execute("测试流式响应", stream=True)

        chunks = []
        async for chunk in stream_gen:
            chunks.append(chunk.content)

        assert len(chunks) > 0
        assert "".join(chunks) != ""

    async def test_conversation_history_limit(self, mock_chat_agent: ChatAgent):
        """测试对话历史长度限制."""
        agent = mock_chat_agent

        # 添加多轮对话（超过限制）
        for i in range(15):
            await agent.execute(f"消息 {i}")

        # 验证历史被限制
        history = await agent.get_history()
        max_messages = agent.settings.memory_config.max_history_length * 2
        assert len(history) <= max_messages

    async def test_error_handling(self, mock_chat_agent: ChatAgent):
        """测试错误处理."""
        agent = mock_chat_agent

        # 测试空消息 - 应该抛出 AgentValidationError
        from app.core.exceptions import AgentValidationError

        with pytest.raises(AgentValidationError):
            await agent.execute("")

        # 测试未初始化
        agent._initialized = False
        with pytest.raises(AgentExecutionError):
            await agent.execute("测试")

    async def test_model_switching(self, mock_chat_agent: ChatAgent):
        """测试模型切换."""
        agent = mock_chat_agent

        # 使用默认模型
        _, model1, _ = await agent.execute("测试")
        assert model1 == "test-model"

        # 切换到其他模型
        with patch.object(agent, "_resolve_model_api_key", return_value="test-key"):
            _, model2, _ = await agent.execute("测试", model="gpt-4")
            # 验证模型对象被更新
            assert agent._model is not None

    async def test_external_history_sync(self, mock_chat_agent: ChatAgent):
        """测试外部历史同步."""
        agent = mock_chat_agent

        # 提供外部历史
        external_history = [
            Message(role="user", content="外部消息 1"),
            Message(role="assistant", content="外部回复 1"),
            Message(role="user", content="外部消息 2"),
            Message(role="assistant", content="外部回复 2"),
        ]

        # 执行对话并传入历史
        await agent.execute("新消息", conversation_history=external_history)

        # 验证历史被同步
        history = await agent.get_history()
        assert len(history) >= 4  # 至少包含外部历史


@pytest.mark.asyncio
class TestMemoryV2Integration:
    """Memory V2 功能集成测试."""

    async def test_fact_extraction(self, mock_chat_agent: ChatAgent):
        """测试事实抽取."""
        agent = mock_chat_agent
        mock_memory = agent.memory_v2

        # 包含重要信息的对话
        await agent.execute("我的名字是张三，我住在北京")

        # 验证事实被抽取
        assert len(mock_memory.add_calls) > 0
        add_call = mock_memory.add_calls[0]
        assert add_call["extract_facts"] is True

    async def test_memory_search(self, mock_chat_agent: ChatAgent):
        """测试记忆搜索."""
        agent = mock_chat_agent
        mock_memory = agent.memory_v2

        # 先添加一些记忆
        await agent.execute("我喜欢 Python")
        await agent.execute("我在学习 FastAPI")

        # 搜索记忆
        results = await mock_memory.search(
            query="编程偏好",
            user_id=agent.user_id,
            memory_type="long_term",
        )

        assert len(results) > 0
        assert results[0].memory_text is not None

    async def test_memory_context_building(self, mock_chat_agent: ChatAgent):
        """测试记忆上下文构建."""
        agent = mock_chat_agent

        # 添加多轮对话
        await agent.execute("我喜欢 Python")
        await agent.execute("FastAPI 很好用")
        await agent.execute("我在做一个 AI 项目")

        # 验证记忆被累积
        history = await agent.get_history()
        assert len(history) >= 6  # 3 rounds * 2 messages

    async def test_memory_cleanup(self, mock_chat_agent: ChatAgent):
        """测试记忆清理."""
        agent = mock_chat_agent
        mock_memory = agent.memory_v2

        # 添加对话
        await agent.execute("测试消息")

        # 清理
        await agent.cleanup()

        # 验证 Memory V2 被清理
        assert not mock_memory.initialized


@pytest.mark.asyncio
class TestAgentLifecycle:
    """Agent 生命周期测试."""

    async def test_initialization(self, test_settings: Settings):
        """测试初始化流程."""
        agent = ChatAgent(test_settings)

        assert not agent.is_initialized
        assert agent._agent is None

        # Mock 初始化
        with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
            with patch("app.agents.chat_agent.Agent", return_value=MockAgent()):
                with patch.object(agent, "_create_embedding_model", return_value=MockEmbeddings()):
                    agent.memory_v2 = MockMemoryV2()
                    agent._model = MockLiteLLM()
                    agent._agent = MockAgent()
                    agent._initialized = True

                    assert agent.is_initialized
                    assert agent._agent is not None

        await agent.cleanup()

    async def test_cleanup(self, mock_chat_agent: ChatAgent):
        """测试资源清理."""
        agent = mock_chat_agent

        # 添加一些数据
        await agent.execute("测试消息")

        # 清理
        await agent.cleanup()

        # 验证状态
        assert not agent.is_initialized
        assert agent._agent is None
        assert len(await agent.get_history()) == 0

    async def test_reinitialization(self, test_settings: Settings):
        """测试重新初始化."""
        agent = ChatAgent(test_settings)

        # Mock 环境
        with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
            with patch("app.agents.chat_agent.Agent", return_value=MockAgent()):
                with patch.object(agent, "_create_embedding_model", return_value=MockEmbeddings()):
                    # 第一次初始化
                    agent.memory_v2 = MockMemoryV2()
                    agent._model = MockLiteLLM()
                    agent._agent = MockAgent()
                    agent._initialized = True

                    # 执行对话
                    await agent.execute("测试 1")

                    # 清理
                    await agent.cleanup()

                    # 重新初始化
                    agent._model = MockLiteLLM()
                    agent._agent = MockAgent()
                    agent.memory_v2 = MockMemoryV2()
                    agent._initialized = True

                    # 应该能正常工作
                    await agent.execute("测试 2")

                    history = await agent.get_history()
                    assert len(history) == 2

        await agent.cleanup()


@pytest.mark.asyncio
class TestErrorScenarios:
    """错误场景测试."""

    async def test_memory_v2_failure_graceful_degradation(self, mock_chat_agent: ChatAgent):
        """测试 Memory V2 失败时的优雅降级."""
        agent = mock_chat_agent

        # 模拟 Memory V2 失败
        agent.memory_v2 = None

        # 应该仍然能够执行（不使用 Memory V2）
        response, _, _ = await agent.execute("测试消息")
        assert response is not None

        # 验证简单记忆仍然工作
        history = await agent.get_history()
        assert len(history) == 2

    async def test_concurrent_requests(self, mock_chat_agent: ChatAgent):
        """测试并发请求."""
        agent = mock_chat_agent

        # 并发执行多个请求
        tasks = [agent.execute(f"消息 {i}") for i in range(5)]

        results = await asyncio.gather(*tasks)

        # 所有请求都应该成功
        assert len(results) == 5
        for response, model, usage in results:
            assert response is not None
            assert model is not None

    async def test_invalid_model_fallback(self, mock_chat_agent: ChatAgent):
        """测试无效模型的回退."""
        agent = mock_chat_agent

        # 使用无效的模型
        with patch.object(agent, "_resolve_model_api_key", return_value=None):
            # 应该使用默认模型或抛出清晰的错误
            try:
                await agent.execute("测试", model="invalid-model")
            except Exception as e:
                # 错误应该是可以理解的
                assert "model" in str(e).lower() or "key" in str(e).lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
