"""
iPhone 17 搜索和推荐测试
"""

import asyncio

from app.agents.chat_agent import ChatAgent
from app.config import Settings


async def main():
    print("=" * 60)
    print("iPhone 17 搜索和推荐测试")
    print("=" * 60)

    settings = Settings()

    print(f"✅ DeepSeek API: {settings.deepseek_api_key[:15]}...")
    print(f"✅ Exa API: {settings.exa_api_key[:15]}...")
    print(f"✅ 模型: {settings.default_model}\n")

    # 初始化 Agent
    agent = ChatAgent(settings)
    await agent.initialize()
    print("✅ Agent 初始化成功\n")

    # iPhone 17 搜索和推荐测试
    print("📱 测试: iPhone 17 信息搜索和配置推荐")
    print("问题: 搜索最新的苹果 iPhone 17 信息，帮我推荐 2 万块买什么配置合适\n")

    try:
        response, model, usage = await agent.execute(
            "搜索最新的苹果 iPhone 17 信息，帮我推荐 2 万块买什么配置合适",
        )
        print(f"回答:\n{response}\n")
        if usage:
            print(f"Token 使用: {usage.total_tokens}\n")
    except Exception as e:
        print(f"❌ 错误: {e}\n")

    # 清理
    await agent.cleanup()
    print("✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(main())
