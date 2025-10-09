"""测试记忆管理功能."""

import asyncio
import os
import uuid
from pathlib import Path

from app.agents.chat_agent import ChatAgent
from app.agents.memory.config import MemoryConfig
from app.config import Settings


async def test_memory_mode():
    """测试内存模式."""
    print("\n" + "=" * 60)
    print("测试 1: 内存模式（默认配置）")
    print("=" * 60)

    # 使用内存模式配置
    config = MemoryConfig(store_type="memory", max_history_length=5)
    settings = Settings(
        memory_config=config,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    )

    agent = ChatAgent(settings)
    await agent.initialize()

    print(f"✅ Agent 初始化完成，会话 ID: {agent.session_id}")

    # 添加一些测试消息
    test_messages = [
        "你好！",
        "我想了解 Python 中的装饰器",
        "能举个例子吗？",
    ]

    for msg in test_messages:
        print(f"\n👤 用户: {msg}")
        response, model, usage = await agent.execute(msg, stream=False)
        print(f"🤖 助手: {response[:100]}...")

    # 获取历史记录
    history = await agent.get_history()
    print(f"\n📊 历史记录数量: {len(history)}")
    print("历史记录内容:")
    for i, msg in enumerate(history, 1):
        print(f"  {i}. [{msg.role}] {msg.content[:50]}...")

    # 清空历史
    await agent.clear_history()
    history_after_clear = await agent.get_history()
    print(f"\n🗑️  清空后历史记录数量: {len(history_after_clear)}")

    # 清理资源
    await agent.cleanup()
    print("✅ 内存模式测试完成\n")


async def test_sqlite_mode():
    """测试 SQLite 持久化模式."""
    print("\n" + "=" * 60)
    print("测试 2: SQLite 持久化模式")
    print("=" * 60)

    # 清理测试数据库
    test_db_path = ".data/test_chat_history.db"
    if Path(test_db_path).exists():
        Path(test_db_path).unlink()
        print(f"🗑️  清理旧的测试数据库: {test_db_path}")

    # 使用 SQLite 模式配置
    test_session_id = f"test-session-{uuid.uuid4()}"
    config = MemoryConfig(
        store_type="sqlite",
        db_path=test_db_path,
        session_id=test_session_id,
        auto_cleanup_days=7,
    )
    settings = Settings(
        memory_config=config,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    )

    # 第一次会话：创建并保存消息
    print(f"\n📝 第一次会话 (Session ID: {test_session_id})")
    agent1 = ChatAgent(settings)
    await agent1.initialize()

    test_messages = [
        "你好，这是持久化测试",
        "请记住这个数字：42",
    ]

    for msg in test_messages:
        print(f"\n👤 用户: {msg}")
        response, model, usage = await agent1.execute(msg, stream=False)
        print(f"🤖 助手: {response[:100]}...")

    history1 = await agent1.get_history()
    print(f"\n📊 第一次会话历史记录数量: {len(history1)}")

    # 清理第一个 Agent
    await agent1.cleanup()
    print("✅ 第一个 Agent 已清理")

    # 第二次会话：使用相同的 session_id，验证持久化
    print(f"\n📝 第二次会话 (相同的 Session ID: {test_session_id})")
    agent2 = ChatAgent(settings)
    await agent2.initialize()

    history2 = await agent2.get_history()
    print(f"\n📊 第二次会话读取到的历史记录数量: {len(history2)}")
    print("历史记录内容:")
    for i, msg in enumerate(history2, 1):
        print(f"  {i}. [{msg.role}] {msg.content[:50]}...")

    # 验证持久化是否成功
    if len(history2) == len(history1):
        print("✅ 持久化验证成功：历史记录数量一致")
    else:
        print(f"❌ 持久化验证失败：期望 {len(history1)}，实际 {len(history2)}")

    # 继续对话
    new_message = "你还记得我刚才让你记住的数字吗？"
    print(f"\n👤 用户: {new_message}")
    response, model, usage = await agent2.execute(new_message, stream=False)
    print(f"🤖 助手: {response[:200]}...")

    # 清理第二个 Agent
    await agent2.cleanup()
    print("✅ SQLite 模式测试完成\n")


async def test_multiple_sessions():
    """测试多会话隔离."""
    print("\n" + "=" * 60)
    print("测试 3: 多会话隔离")
    print("=" * 60)

    test_db_path = ".data/test_multi_session.db"
    if Path(test_db_path).exists():
        Path(test_db_path).unlink()

    # 创建两个不同的会话
    session1_id = f"session-1-{uuid.uuid4()}"
    session2_id = f"session-2-{uuid.uuid4()}"

    # 会话 1
    config1 = MemoryConfig(
        store_type="sqlite", db_path=test_db_path, session_id=session1_id
    )
    settings1 = Settings(
        memory_config=config1,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    )
    agent1 = ChatAgent(settings1)
    await agent1.initialize()

    print(f"\n📝 会话 1 (ID: {session1_id[:8]}...)")
    await agent1.execute("我喜欢Python", stream=False)
    history1 = await agent1.get_history()
    print(f"会话 1 历史记录数量: {len(history1)}")

    # 会话 2
    config2 = MemoryConfig(
        store_type="sqlite", db_path=test_db_path, session_id=session2_id
    )
    settings2 = Settings(
        memory_config=config2,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    )
    agent2 = ChatAgent(settings2)
    await agent2.initialize()

    print(f"\n📝 会话 2 (ID: {session2_id[:8]}...)")
    await agent2.execute("我喜欢JavaScript", stream=False)
    history2 = await agent2.get_history()
    print(f"会话 2 历史记录数量: {len(history2)}")

    # 验证隔离
    if len(history1) == 2 and len(history2) == 2:
        print("✅ 会话隔离验证成功：两个会话独立存储")
    else:
        print(
            f"❌ 会话隔离验证失败：会话1={len(history1)}，会话2={len(history2)}"
        )

    # 清理
    await agent1.cleanup()
    await agent2.cleanup()
    print("✅ 多会话隔离测试完成\n")


async def test_history_limit():
    """测试历史记录长度限制."""
    print("\n" + "=" * 60)
    print("测试 4: 历史记录长度限制")
    print("=" * 60)

    # 设置最大历史长度为 3
    config = MemoryConfig(store_type="memory", max_history_length=3)
    settings = Settings(
        memory_config=config,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    )

    agent = ChatAgent(settings)
    await agent.initialize()

    # 添加超过限制的消息
    print(f"\n📝 添加 5 条消息（限制为 3 轮 = 6 条消息）")
    for i in range(5):
        await agent.execute(f"测试消息 {i+1}", stream=False)
        print(f"  添加消息 {i+1}")

    history = await agent.get_history()
    print(f"\n📊 最终历史记录数量: {len(history)} (期望 ≤ 6)")

    if len(history) <= 6:
        print("✅ 历史记录长度限制验证成功")
    else:
        print(f"❌ 历史记录长度限制验证失败：期望 ≤6，实际 {len(history)}")

    await agent.cleanup()
    print("✅ 历史记录长度限制测试完成\n")


async def main():
    """运行所有测试."""
    print("\n" + "=" * 60)
    print("🧪 开始测试记忆管理功能")
    print("=" * 60)

    try:
        # 测试 1: 内存模式
        await test_memory_mode()

        # 测试 2: SQLite 持久化模式
        await test_sqlite_mode()

        # 测试 3: 多会话隔离
        await test_multiple_sessions()

        # 测试 4: 历史记录长度限制
        await test_history_limit()

        print("\n" + "=" * 60)
        print("✅ 所有测试完成")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
