"""AgentOrchestrator 集成测试."""

import pytest

from app.agents.orchestrator import AgentOrchestrator
from app.config import Settings
from app.core.exceptions import AgentExecutionError


# ==================== Fixtures ====================


@pytest.fixture
def test_settings() -> Settings:
    """创建测试配置."""
    return Settings(
        deepseek_api_key="test-key",
        default_model="test-model",
    )


@pytest.fixture
async def orchestrator(test_settings: Settings) -> AgentOrchestrator:
    """创建并初始化 Orchestrator."""
    orch = AgentOrchestrator(test_settings)
    await orch.initialize()
    yield orch
    await orch.cleanup()


# ==================== 基础功能测试 ====================


@pytest.mark.asyncio
class TestOrchestratorBasics:
    """Orchestrator 基础功能测试."""

    async def test_initialization(self, test_settings: Settings):
        """测试 Orchestrator 初始化."""
        orch = AgentOrchestrator(test_settings)

        assert not orch.is_initialized

        await orch.initialize()

        assert orch.is_initialized

        await orch.cleanup()

    async def test_cleanup(self, orchestrator: AgentOrchestrator):
        """测试资源清理."""
        assert orchestrator.is_initialized

        await orchestrator.cleanup()

        assert not orchestrator.is_initialized

    async def test_execute_not_implemented(self, orchestrator: AgentOrchestrator):
        """测试 execute 方法（当前未实现）."""
        with pytest.raises(NotImplementedError, match="not implemented yet"):
            await orchestrator.execute("test")


# ==================== 生命周期测试 ====================


@pytest.mark.asyncio
class TestOrchestratorLifecycle:
    """Orchestrator 生命周期测试."""

    async def test_context_manager(self, test_settings: Settings):
        """测试异步上下文管理器."""
        orch = AgentOrchestrator(test_settings)

        assert not orch.is_initialized

        async with orch as orchestrator:
            assert orchestrator.is_initialized

        assert not orch.is_initialized

    async def test_reinitialization(self, test_settings: Settings):
        """测试重新初始化."""
        orch = AgentOrchestrator(test_settings)

        # 第一次初始化
        await orch.initialize()
        assert orch.is_initialized

        # 清理
        await orch.cleanup()
        assert not orch.is_initialized

        # 重新初始化
        await orch.initialize()
        assert orch.is_initialized

        await orch.cleanup()


# ==================== 配置访问测试 ====================


@pytest.mark.asyncio
class TestOrchestratorConfiguration:
    """Orchestrator 配置测试."""

    async def test_settings_access(self, orchestrator: AgentOrchestrator):
        """测试配置访问."""
        assert orchestrator.settings is not None
        assert orchestrator.settings.default_model == "test-model"
        assert orchestrator.settings.deepseek_api_key == "test-key"


# ==================== 未来扩展测试（预留）====================


@pytest.mark.asyncio
@pytest.mark.skip(reason="未来功能：多 Agent 协调")
class TestMultiAgentCoordination:
    """多 Agent 协调测试（预留）."""

    async def test_add_agent(self, orchestrator: AgentOrchestrator):
        """测试添加 Agent."""
        # 未来实现：orchestrator.add_agent(agent)
        pass

    async def test_route_request(self, orchestrator: AgentOrchestrator):
        """测试请求路由."""
        # 未来实现：orchestrator.route("task", target="chat")
        pass

    async def test_parallel_execution(self, orchestrator: AgentOrchestrator):
        """测试并行执行."""
        # 未来实现：orchestrator.execute_parallel([task1, task2])
        pass


# ==================== 错误处理测试 ====================


@pytest.mark.asyncio
class TestOrchestratorErrorHandling:
    """Orchestrator 错误处理测试."""

    async def test_execute_before_initialization(self, test_settings: Settings):
        """测试未初始化就执行."""
        orch = AgentOrchestrator(test_settings)

        # 虽然 execute 未实现，但应该能检测到未初始化状态
        # （如果未来实现了初始化检查）
        assert not orch.is_initialized

    async def test_cleanup_idempotence(self, orchestrator: AgentOrchestrator):
        """测试重复清理."""
        await orchestrator.cleanup()
        assert not orchestrator.is_initialized

        # 重复清理不应该出错
        await orchestrator.cleanup()
        assert not orchestrator.is_initialized


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
