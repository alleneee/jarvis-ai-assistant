"""ChatAgent 测试用例."""

import pytest

from app.agents.chat_agent import ChatAgent
from app.config import Settings
from app.core.exceptions import AgentExecutionError, AgentValidationError


@pytest.fixture
def test_settings() -> Settings:
    """创建测试配置."""
    return Settings(
        deepseek_api_key="test-key",
        default_model="deepseek/deepseek-chat",
    )


@pytest.fixture
async def chat_agent(test_settings: Settings) -> ChatAgent:
    """创建并初始化 ChatAgent."""
    agent = ChatAgent(test_settings)
    await agent.initialize()
    return agent


@pytest.mark.asyncio
async def test_chat_agent_initialization(test_settings: Settings) -> None:
    """测试 Agent 初始化."""
    agent = ChatAgent(test_settings)
    assert not agent.is_initialized

    await agent.initialize()
    assert agent.is_initialized
    assert agent._agent is not None

    await agent.cleanup()
    assert not agent.is_initialized


@pytest.mark.asyncio
async def test_chat_agent_validation(chat_agent: ChatAgent) -> None:
    """测试输入验证."""
    # 测试空消息
    with pytest.raises(AgentValidationError):
        await chat_agent.execute("")

    with pytest.raises(AgentValidationError):
        await chat_agent.execute("   ")


@pytest.mark.asyncio
async def test_chat_agent_conversation_history(chat_agent: ChatAgent) -> None:
    """测试对话历史管理."""
    assert len(await chat_agent.get_history()) == 0

    # 添加消息到历史
    await chat_agent._update_history("你好", "你好！我是助手")
    assert len(await chat_agent.get_history()) == 2

    # 清空历史
    await chat_agent.clear_history()
    assert len(await chat_agent.get_history()) == 0


@pytest.mark.asyncio
async def test_chat_agent_history_limit(chat_agent: ChatAgent) -> None:
    """测试对话历史长度限制."""
    # 添加超过限制的消息
    for i in range(15):
        await chat_agent._update_history(f"消息 {i}", f"回复 {i}")

    # 历史应该被限制在 20 条消息（10 轮对话，每轮 2 条消息）
    assert len(await chat_agent.get_history()) == 20


@pytest.mark.asyncio
async def test_chat_agent_cleanup(chat_agent: ChatAgent) -> None:
    """测试资源清理."""
    await chat_agent._update_history("测试", "回复")
    assert len(await chat_agent.get_history()) > 0

    await chat_agent.cleanup()
    assert len(await chat_agent.get_history()) == 0
    assert not chat_agent.is_initialized


@pytest.mark.asyncio
async def test_chat_agent_execution_without_initialization(
    test_settings: Settings,
) -> None:
    """测试未初始化就执行."""
    agent = ChatAgent(test_settings)

    with pytest.raises(AgentExecutionError):
        await agent.execute("你好")
