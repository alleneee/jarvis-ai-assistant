"""
简化版 Exa 搜索测试
"""

import asyncio

from app.agents.chat_agent import ChatAgent
from app.config import Settings


async def main():
    print("=" * 60)
    print("简化版 Exa 搜索测试")
    print("=" * 60)

    settings = Settings()

    print(f"✅ DeepSeek API: {settings.deepseek_api_key[:15]}...")
    print(f"✅ Exa API: {settings.exa_api_key[:15]}...")
    print(f"✅ 模型: {settings.default_model}\n")

    # 初始化 Agent
    agent = ChatAgent(settings)
    await agent.initialize()
    print("✅ Agent 初始化成功\n")

    # 简单测试 - 不需要搜索
    print("📝 测试1: 简单问题(不需要搜索)")
    print("问题: 1+1等于几？\n")

    try:
        response, model, usage = await agent.execute("1+1等于几？用一句话回答")
        print(f"回答: {response}")
        if usage:
            print(f"Token: {usage.total_tokens}\n")
    except Exception as e:
        print(f"❌ 错误: {e}\n")

    # 清理
    await agent.cleanup()
    print("✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(main())
