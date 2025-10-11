"""
测试 Exa 搜索工具集成

运行此脚本前请确保:
1. 已设置 EXA_API_KEY 环境变量
2. 虚拟环境已激活: source .venv/bin/activate
"""

import asyncio

from app.agents.chat_agent import ChatAgent
from app.config import Settings


async def test_with_exa():
    """测试带 Exa 搜索的 Agent"""
    print("=" * 60)
    print("测试 Exa 搜索集成")
    print("=" * 60)

    settings = Settings()

    # 检查 Exa API Key
    if not settings.exa_api_key:
        print("\n⚠️  未配置 EXA_API_KEY")
        print("   请在 .env 文件中设置 EXA_API_KEY=your_api_key")
        print("   或通过环境变量设置: export EXA_API_KEY=your_api_key")
        print("\n继续测试但无法使用网络搜索功能...\n")
    else:
        print(f"✅ Exa API Key已配置: {settings.exa_api_key[:10]}...")

    print(f"✅ DeepSeek API Key已配置: {settings.deepseek_api_key[:10]}...")
    print(f"   模型: {settings.default_model}\n")

    # 初始化 Agent
    agent = ChatAgent(settings)
    await agent.initialize()
    print("✅ ChatAgent 初始化成功\n")

    # 测试1: 需要搜索的问题
    print("📝 测试1: 需要网络搜索的问题")
    print("   问题: 2024年诺贝尔物理学奖颁给了谁？")
    print("   助手: ", end="", flush=True)

    response, model_used, usage = await agent.execute(
        "2024年诺贝尔物理学奖颁给了谁？请提供获奖者姓名和获奖原因"
    )
    print(response)
    if usage:
        print(f"   Token使用: {usage.prompt_tokens}+{usage.completion_tokens}={usage.total_tokens}")
    print()

    # 测试2: 不需要搜索的问题
    print("📝 测试2: 不需要搜索的问题")
    print("   问题: 什么是Python？")
    print("   助手: ", end="", flush=True)

    response2, _, usage2 = await agent.execute("用一句话介绍什么是Python编程语言")
    print(response2)
    if usage2:
        print(
            f"   Token使用: {usage2.prompt_tokens}+{usage2.completion_tokens}={usage2.total_tokens}"
        )
    print()

    # 测试3: 实时信息查询
    if settings.exa_api_key:
        print("📝 测试3: 实时信息查询")
        print("   问题: 今天硅谷有什么重要的科技新闻？")
        print("   助手: ", end="", flush=True)

        response3, _, usage3 = await agent.execute(
            "今天硅谷有什么重要的科技新闻吗？请搜索并总结最新的新闻"
        )
        print(response3)
        if usage3:
            print(
                f"   Token使用: {usage3.prompt_tokens}+{usage3.completion_tokens}={usage3.total_tokens}"
            )
        print()

    # 清理资源
    await agent.cleanup()
    print("✅ 测试完成！")


async def test_without_exa():
    """测试没有 Exa 时的降级行为"""
    print("=" * 60)
    print("测试未配置 Exa 时的降级行为")
    print("=" * 60)

    # 临时移除 Exa API Key
    settings = Settings()
    original_key = settings.exa_api_key
    settings.exa_api_key = ""

    agent = ChatAgent(settings)
    await agent.initialize()
    print("✅ ChatAgent 初始化成功(无 Exa)\n")

    print("📝 提问: Python有哪些优点？")
    response, _, usage = await agent.execute("Python编程语言有哪些主要优点？")
    print(f"   助手: {response}")
    if usage:
        print(f"   Token使用: {usage.prompt_tokens}+{usage.completion_tokens}={usage.total_tokens}")

    await agent.cleanup()
    print("\n✅ 降级测试完成！\n")


async def main():
    """主测试函数"""
    try:
        # 测试带 Exa 的完整功能
        await test_with_exa()

        print("\n" + "=" * 60 + "\n")

        # 测试降级行为
        # await test_without_exa()

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
