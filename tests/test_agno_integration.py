#!/usr/bin/env python3
"""测试 Agno 2.0+ 集成."""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from app.agents.chat_agent import ChatAgent
from app.config import Settings


async def test_chat_agent():
    """测试 ChatAgent 基本功能."""
    print("=" * 60)
    print("测试 Agno 2.0+ 集成")
    print("=" * 60)

    # 加载配置
    settings = Settings()
    print("\n✅ 配置加载成功")
    print(f"   - 模型: {settings.default_model}")
    print(f"   - API Key: {settings.deepseek_api_key[:10]}...")

    # 创建并初始化 Agent
    print("\n🔧 初始化 ChatAgent...")
    agent = ChatAgent(settings)
    await agent.initialize()
    print("✅ ChatAgent 初始化成功")

    try:
        # 测试1: 简单对话
        print("\n📝 测试1: 简单对话")
        user_message = "你好，请用一句话介绍你自己"
        print(f"   用户: {user_message}")

        response, model_used, usage = await agent.execute(user_message)

        print(f"   助手: {response}")
        print(f"   模型: {model_used}")
        if usage:
            print(
                f"   使用: {usage.prompt_tokens}+{usage.completion_tokens}={usage.total_tokens} tokens"
            )

        # 测试2: 流式对话
        print("\n📝 测试2: 流式响应")
        user_message = "用3个词描述 Python"
        print(f"   用户: {user_message}")
        print("   助手: ", end="", flush=True)

        full_response = []
        # 直接调用 _execute_stream 获取异步生成器
        async for chunk in agent._execute_stream(user_message):
            content = chunk.content
            full_response.append(content)
            print(content, end="", flush=True)
        print()  # 换行

        # 测试3: 对话历史
        print("\n📝 测试3: 对话历史")
        history = agent.get_history()
        print(f"   历史记录数: {len(history)} 条消息")
        if history:
            print("   最后一轮:")
            print(f"     - 用户: {history[-2].content[:50]}...")
            print(f"     - 助手: {history[-1].content[:50]}...")

        print("\n✅ 所有测试通过！")

    finally:
        # 清理资源
        await agent.cleanup()
        print("\n🧹 资源清理完成")


async def main():
    """主函数."""
    try:
        await test_chat_agent()
        print("\n" + "=" * 60)
        print("🎉 Agno 2.0+ 集成测试成功！")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
