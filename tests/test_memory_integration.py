"""记忆功能专项集成测试 - 简单记忆和 Memory V2 的完整集成."""

import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.chat_agent import ChatAgent
from app.agents.memory import InMemoryStore
from app.agents.memory_v2 import MemoryManager
from app.agents.memory_v2.models import (
    LongTermMemory,
    MemoryAddResult,
)
from app.config import MemoryV2Config, Settings

# 重用 Mock 类
from tests.test_agents.test_chat_agent_integration import (
    MockEmbeddings,
    MockLiteLLM,
    MockLLMWrapper,
)


# ==================== 简单记忆测试 ====================


@pytest.mark.asyncio
class TestSimpleMemory:
    """简单记忆存储的集成测试."""

    async def test_in_memory_store_basic_operations(self):
        """测试 InMemoryStore 基本操作."""
        store = InMemoryStore(max_history_length=5)

        session_id = "test-session-1"

        # 添加消息
        await store.add_message(session_id, "user", "消息 1")
        await store.add_message(session_id, "assistant", "回复 1")
        await store.add_message(session_id, "user", "消息 2")
        await store.add_message(session_id, "assistant", "回复 2")

        # 获取消息
        messages = await store.get_messages(session_id)
        assert len(messages) == 4

        # 验证顺序
        assert messages[0].role == "user"
        assert messages[0].content == "消息 1"
        assert messages[1].role == "assistant"
        assert messages[1].content == "回复 1"

    async def test_memory_length_limit(self):
        """测试记忆长度限制."""
        store = InMemoryStore(max_history_length=3)  # 3 轮对话 = 6 条消息

        session_id = "test-session-limit"

        # 添加超过限制的消息
        for i in range(10):
            await store.add_message(session_id, "user", f"消息 {i}")
            await store.add_message(session_id, "assistant", f"回复 {i}")

        # 应该只保留最近的 6 条
        messages = await store.get_messages(session_id)
        assert len(messages) == 6

        # 验证是最近的消息
        assert messages[0].content == "消息 7"

    async def test_multiple_sessions(self):
        """测试多会话隔离."""
        store = InMemoryStore(max_history_length=10)

        session1 = "session-1"
        session2 = "session-2"

        # Session 1
        await store.add_message(session1, "user", "Session 1 消息")
        await store.add_message(session1, "assistant", "Session 1 回复")

        # Session 2
        await store.add_message(session2, "user", "Session 2 消息")
        await store.add_message(session2, "assistant", "Session 2 回复")

        # 验证隔离
        messages1 = await store.get_messages(session1)
        messages2 = await store.get_messages(session2)

        assert len(messages1) == 2
        assert len(messages2) == 2
        assert messages1[0].content == "Session 1 消息"
        assert messages2[0].content == "Session 2 消息"

    async def test_clear_session(self):
        """测试清空会话."""
        store = InMemoryStore(max_history_length=10)

        session_id = "clear-test"

        # 添加消息
        await store.add_message(session_id, "user", "测试")
        await store.add_message(session_id, "assistant", "回复")

        assert len(await store.get_messages(session_id)) == 2

        # 清空
        await store.clear_session(session_id)

        assert len(await store.get_messages(session_id)) == 0


# ==================== Memory V2 集成测试 ====================


@pytest.mark.asyncio
class TestMemoryV2Integration:
    """Memory V2 完整集成测试."""

    @pytest.fixture
    async def memory_manager(self):
        """创建 Mock MemoryManager."""
        config = MemoryV2Config(
            short_term_type="memory",
            short_term_max_messages=10,
            enable_fact_extraction=True,
            postgres_url="postgresql://localhost:5432/test",
        )

        mock_llm = MockLLMWrapper()
        mock_embedding = MockEmbeddings()

        manager = MemoryManager(config, mock_llm, mock_embedding)

        # Mock 长期存储的初始化
        with patch.object(manager.long_term, "initialize", return_value=None):
            await manager.initialize()

        yield manager

        # 清理
        await manager.cleanup()

    async def test_short_term_message_storage(self, memory_manager: MemoryManager):
        """测试短期消息存储."""
        user_id = "user-123"

        messages = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！"},
        ]

        # 添加消息
        result = await memory_manager.add(
            messages=messages,
            user_id=user_id,
            extract_facts=False,  # 先不提取事实
        )

        assert result.short_term_added == 2

        # 检索短期记忆
        short_memories = await memory_manager.search(
            query="",
            user_id=user_id,
            memory_type="short_term",
        )

        assert len(short_memories) == 2

    async def test_fact_extraction_workflow(self, memory_manager: MemoryManager):
        """测试事实抽取工作流."""
        user_id = "user-fact-test"

        messages = [
            {"role": "user", "content": "我喜欢 Python 编程"},
            {"role": "assistant", "content": "Python 是个不错的选择！"},
        ]

        # Mock 长期存储操作
        with patch.object(
            memory_manager.long_term,
            "search",
            return_value=[],
        ):
            with patch.object(
                memory_manager.long_term,
                "add",
                return_value=uuid.uuid4(),
            ) as mock_add:
                result = await memory_manager.add(
                    messages=messages,
                    user_id=user_id,
                    extract_facts=True,
                )

                # 验证事实被提取
                assert result.facts_extracted is not None
                assert len(result.facts_extracted) > 0

                # 验证长期存储被调用
                assert mock_add.called

    async def test_memory_search(self, memory_manager: MemoryManager):
        """测试记忆搜索."""
        user_id = "user-search-test"

        # Mock 搜索结果
        mock_results = [
            LongTermMemory(
                id=uuid.uuid4(),
                user_id=user_id,
                memory_text="用户喜欢 Python",
                embedding=[0.1] * 1536,
                score=0.95,
            )
        ]

        with patch.object(
            memory_manager.long_term,
            "search",
            return_value=mock_results,
        ):
            results = await memory_manager.search(
                query="编程偏好",
                user_id=user_id,
                memory_type="long_term",
            )

            assert len(results) == 1
            assert results[0].memory_text == "用户喜欢 Python"

    async def test_memory_context_retrieval(self, memory_manager: MemoryManager):
        """测试记忆上下文检索."""
        user_id = "user-context-test"

        # 添加短期记忆
        short_messages = [
            {"role": "user", "content": "最近的消息 1"},
            {"role": "assistant", "content": "回复 1"},
        ]

        await memory_manager.add(
            messages=short_messages,
            user_id=user_id,
            extract_facts=False,
        )

        # Mock 长期记忆搜索
        with patch.object(
            memory_manager.long_term,
            "search",
            return_value=[
                LongTermMemory(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    memory_text="长期记忆内容",
                    embedding=[0.1] * 1536,
                    score=0.9,
                )
            ],
        ):
            context = await memory_manager.get_context(
                user_id=user_id,
                current_query="查询内容",
                include_short=True,
                include_long=True,
            )

            # 验证上下文包含短期和长期记忆
            assert len(context.short_term) > 0
            assert len(context.long_term) > 0


# ==================== ChatAgent 记忆集成测试 ====================


@pytest.mark.asyncio
class TestChatAgentMemoryIntegration:
    """ChatAgent 与记忆系统的完整集成测试."""

    @pytest.fixture
    async def agent_with_memory(self):
        """创建带记忆功能的 ChatAgent."""
        settings = Settings(
            deepseek_api_key="test-key",
            default_model="test-model",
        )

        agent = ChatAgent(settings)

        # Mock 外部依赖
        with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
            with patch("app.agents.chat_agent.Agent") as MockAgent:
                mock_agent_instance = MagicMock()
                mock_agent_instance.arun = AsyncMock(
                    return_value=MagicMock(
                        content="测试回复",
                        metrics=MagicMock(
                            input_tokens=10,
                            output_tokens=20,
                            total_tokens=30,
                        ),
                    )
                )
                MockAgent.return_value = mock_agent_instance

                # Mock Memory V2
                with patch.object(agent, "_create_embedding_model", return_value=MockEmbeddings()):
                    mock_memory = AsyncMock(spec=MemoryManager)
                    mock_memory.initialize = AsyncMock()
                    mock_memory.add = AsyncMock(
                        return_value=MemoryAddResult(
                            short_term_added=2,
                            facts_extracted=["测试事实"],
                        )
                    )
                    agent.memory_v2 = mock_memory

                    agent._model = MockLiteLLM()
                    agent._agent = mock_agent_instance
                    agent._initialized = True

                    yield agent

                    await agent.cleanup()

    async def test_conversation_with_memory_tracking(self, agent_with_memory: ChatAgent):
        """测试对话中的记忆追踪."""
        agent = agent_with_memory

        # 第一轮对话
        response1, _, _ = await agent.execute("我叫张三")
        assert response1 is not None

        # 验证简单记忆被更新
        history = await agent.get_history()
        assert len(history) == 2

        # 第二轮对话
        response2, _, _ = await agent.execute("我喜欢 Python")

        # 验证历史累积
        history2 = await agent.get_history()
        assert len(history2) == 4

    async def test_memory_v2_fact_extraction_in_conversation(
        self, agent_with_memory: ChatAgent
    ):
        """测试对话中的 Memory V2 事实抽取."""
        agent = agent_with_memory

        # 包含重要信息的对话
        await agent.execute("我是一名 Python 开发工程师，专注于 FastAPI")

        # 验证 Memory V2 被调用
        assert agent.memory_v2.add.called

        # 验证传入的参数
        call_args = agent.memory_v2.add.call_args
        assert call_args[1]["extract_facts"] is True

    async def test_cross_session_memory_isolation(self, agent_with_memory: ChatAgent):
        """测试跨会话的记忆隔离."""
        agent = agent_with_memory

        # Session 1
        await agent.execute("Session 1 消息", session_id="session-1")
        history1 = await agent.get_history()

        # Session 2
        await agent.execute("Session 2 消息", session_id="session-2")
        history2 = await agent.get_history()

        # Session 2 应该不包含 Session 1 的消息
        assert history2[0].content == "Session 2 消息"

    async def test_memory_cleanup_on_agent_cleanup(self, agent_with_memory: ChatAgent):
        """测试 Agent 清理时的记忆清理."""
        agent = agent_with_memory

        # 添加一些对话
        await agent.execute("测试消息 1")
        await agent.execute("测试消息 2")

        # 清理
        await agent.cleanup()

        # 验证记忆被清理
        history = await agent.get_history()
        assert len(history) == 0


# ==================== 边界情况和错误处理 ====================


@pytest.mark.asyncio
class TestMemoryErrorHandling:
    """记忆功能的错误处理测试."""

    async def test_memory_v2_initialization_failure(self):
        """测试 Memory V2 初始化失败的优雅降级."""
        settings = Settings(
            deepseek_api_key="test-key",
            default_model="test-model",
        )

        agent = ChatAgent(settings)

        # Mock 初始化失败
        with patch("app.agents.chat_agent.LiteLLM", return_value=MockLiteLLM()):
            with patch("app.agents.chat_agent.Agent") as MockAgent:
                mock_agent_instance = MagicMock()
                mock_agent_instance.arun = AsyncMock(
                    return_value=MagicMock(
                        content="测试回复",
                        metrics=MagicMock(
                            input_tokens=10,
                            output_tokens=20,
                            total_tokens=30,
                        ),
                    )
                )
                MockAgent.return_value = mock_agent_instance

                # Memory V2 初始化失败
                with patch.object(
                    agent,
                    "_create_embedding_model",
                    side_effect=Exception("Embedding 初始化失败"),
                ):
                    agent._model = MockLiteLLM()
                    agent._agent = mock_agent_instance
                    agent._initialized = True
                    agent.memory_v2 = None  # 模拟失败

                    # 应该仍然能够正常工作
                    response, _, _ = await agent.execute("测试消息")
                    assert response is not None

        await agent.cleanup()

    async def test_concurrent_memory_operations(self):
        """测试并发记忆操作."""
        store = InMemoryStore(max_history_length=20)

        session_id = "concurrent-test"

        # 并发添加消息
        tasks = [
            store.add_message(session_id, "user", f"消息 {i}")
            for i in range(10)
        ]

        await asyncio.gather(*tasks)

        # 验证所有消息都被添加
        messages = await store.get_messages(session_id)
        assert len(messages) == 10


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
