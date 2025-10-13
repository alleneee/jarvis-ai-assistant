"""BaseAgent 抽象基类测试."""

import pytest

from app.agents.base import BaseAgent
from app.config import Settings


# ==================== Mock Agent 实现 ====================


class MockAgent(BaseAgent):
    """用于测试的 Mock Agent."""

    def __init__(self, settings: Settings) -> None:
        """初始化 Mock Agent."""
        super().__init__(settings)
        self.initialize_called = False
        self.execute_called = False
        self.cleanup_called = False
        self.execute_result = "mock_result"

    async def initialize(self) -> None:
        """Mock 初始化."""
        self.initialize_called = True
        self._initialized = True

    async def execute(self, *args, **kwargs):
        """Mock 执行."""
        if not self._initialized:
            raise RuntimeError("Agent not initialized")
        self.execute_called = True
        return self.execute_result

    async def cleanup(self) -> None:
        """Mock 清理."""
        self.cleanup_called = True
        self._initialized = False


class FailingInitAgent(BaseAgent):
    """初始化失败的 Agent."""

    async def initialize(self) -> None:
        """初始化失败."""
        raise RuntimeError("Initialization failed")

    async def execute(self, *args, **kwargs):
        """执行."""
        return "result"

    async def cleanup(self) -> None:
        """清理."""
        self._initialized = False


# ==================== Fixtures ====================


@pytest.fixture
def test_settings() -> Settings:
    """创建测试配置."""
    return Settings(
        deepseek_api_key="test-key",
        default_model="test-model",
    )


@pytest.fixture
def mock_agent(test_settings: Settings) -> MockAgent:
    """创建 Mock Agent."""
    return MockAgent(test_settings)


# ==================== 基础功能测试 ====================


@pytest.mark.asyncio
class TestBaseAgentBasics:
    """BaseAgent 基础功能测试."""

    async def test_initialization(self, mock_agent: MockAgent):
        """测试初始化流程."""
        # 初始状态
        assert not mock_agent.is_initialized
        assert not mock_agent.initialize_called

        # 初始化
        await mock_agent.initialize()

        assert mock_agent.is_initialized
        assert mock_agent.initialize_called

    async def test_execute_requires_initialization(self, mock_agent: MockAgent):
        """测试执行前必须初始化."""
        # 未初始化时执行应该失败
        with pytest.raises(RuntimeError, match="not initialized"):
            await mock_agent.execute()

        # 初始化后执行应该成功
        await mock_agent.initialize()
        result = await mock_agent.execute()
        assert result == "mock_result"
        assert mock_agent.execute_called

    async def test_cleanup(self, mock_agent: MockAgent):
        """测试资源清理."""
        await mock_agent.initialize()
        assert mock_agent.is_initialized

        await mock_agent.cleanup()

        assert not mock_agent.is_initialized
        assert mock_agent.cleanup_called

    async def test_settings_access(self, mock_agent: MockAgent):
        """测试配置访问."""
        assert mock_agent.settings is not None
        assert mock_agent.settings.default_model == "test-model"


# ==================== 异步上下文管理器测试 ====================


@pytest.mark.asyncio
class TestAsyncContextManager:
    """异步上下文管理器测试."""

    async def test_context_manager_lifecycle(self, mock_agent: MockAgent):
        """测试异步上下文管理器完整生命周期."""
        assert not mock_agent.is_initialized

        # 使用 async with 语法
        async with mock_agent as agent:
            # 进入时应该已初始化
            assert agent.is_initialized
            assert agent.initialize_called

            # 在上下文中执行
            result = await agent.execute()
            assert result == "mock_result"

        # 退出时应该已清理
        assert not mock_agent.is_initialized
        assert mock_agent.cleanup_called

    async def test_context_manager_exception_handling(
        self, test_settings: Settings
    ):
        """测试上下文管理器异常处理."""
        agent = MockAgent(test_settings)

        try:
            async with agent:
                # 在上下文中抛出异常
                raise ValueError("Test exception")
        except ValueError:
            pass

        # 即使有异常，cleanup 也应该被调用
        assert agent.cleanup_called
        assert not agent.is_initialized

    async def test_context_manager_initialization_failure(
        self, test_settings: Settings
    ):
        """测试初始化失败时的上下文管理器行为."""
        agent = FailingInitAgent(test_settings)

        with pytest.raises(RuntimeError, match="Initialization failed"):
            async with agent:
                pass

        # 初始化失败，不应该标记为已初始化
        assert not agent.is_initialized

    async def test_nested_context_managers(self, test_settings: Settings):
        """测试嵌套上下文管理器."""
        agent1 = MockAgent(test_settings)
        agent2 = MockAgent(test_settings)

        async with agent1:
            assert agent1.is_initialized

            async with agent2:
                assert agent2.is_initialized

                # 两个 agent 都应该处于活动状态
                await agent1.execute()
                await agent2.execute()

            # agent2 退出后应该被清理
            assert not agent2.is_initialized
            assert agent2.cleanup_called

        # agent1 退出后也应该被清理
        assert not agent1.is_initialized
        assert agent1.cleanup_called


# ==================== 生命周期状态测试 ====================


@pytest.mark.asyncio
class TestLifecycleStates:
    """生命周期状态转换测试."""

    async def test_initialization_idempotence(self, mock_agent: MockAgent):
        """测试重复初始化."""
        await mock_agent.initialize()
        assert mock_agent.is_initialized

        # 重复初始化（实际项目中应避免，但测试行为）
        await mock_agent.initialize()
        assert mock_agent.is_initialized

    async def test_cleanup_idempotence(self, mock_agent: MockAgent):
        """测试重复清理."""
        await mock_agent.initialize()
        await mock_agent.cleanup()
        assert not mock_agent.is_initialized

        # 重复清理
        await mock_agent.cleanup()
        assert not mock_agent.is_initialized

    async def test_reinitialization(self, mock_agent: MockAgent):
        """测试重新初始化."""
        # 第一次初始化
        await mock_agent.initialize()
        result1 = await mock_agent.execute()
        assert result1 == "mock_result"

        # 清理
        await mock_agent.cleanup()

        # 重置计数器
        mock_agent.initialize_called = False
        mock_agent.execute_called = False

        # 重新初始化
        await mock_agent.initialize()
        result2 = await mock_agent.execute()
        assert result2 == "mock_result"

        # 验证状态
        assert mock_agent.initialize_called
        assert mock_agent.execute_called


# ==================== 并发场景测试 ====================


@pytest.mark.asyncio
class TestConcurrentScenarios:
    """并发场景测试."""

    async def test_concurrent_execute(self, mock_agent: MockAgent):
        """测试并发执行."""
        import asyncio

        await mock_agent.initialize()

        # 并发执行多次
        tasks = [mock_agent.execute() for _ in range(5)]
        results = await asyncio.gather(*tasks)

        # 所有执行都应该成功
        assert len(results) == 5
        assert all(r == "mock_result" for r in results)

    async def test_concurrent_initialization(self, test_settings: Settings):
        """测试并发初始化（边界情况）."""
        import asyncio

        agents = [MockAgent(test_settings) for _ in range(3)]

        # 并发初始化
        await asyncio.gather(*[agent.initialize() for agent in agents])

        # 所有 agent 都应该初始化成功
        assert all(agent.is_initialized for agent in agents)

        # 清理
        await asyncio.gather(*[agent.cleanup() for agent in agents])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
