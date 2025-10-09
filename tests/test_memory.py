"""完整的 Memory V2 功能测试."""

import asyncio
import httpx


async def test_memory_functionality():
    """测试完整的记忆功能."""
    url = "http://localhost:8000/api/v1/chat"

    print("=" * 60)
    print("Memory V2 功能测试")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=60.0) as client:
        # 测试 1: 建立个人信息
        print("\n【测试 1】建立个人信息...")
        payload1 = {
            "message": "你好，我叫张三，是一名 Python 开发工程师，在上海工作。"
        }

        response1 = await client.post(url, json=payload1)
        if response1.status_code == 200:
            data1 = response1.json()
            print(f"✅ AI 回复: {data1['response'][:100]}...")
        else:
            print(f"❌ 错误: {response1.status_code}")
            return

        # 等待一下让事实提取完成
        await asyncio.sleep(2)

        # 测试 2: 建立兴趣爱好
        print("\n【测试 2】建立兴趣爱好...")
        payload2 = {
            "message": "我喜欢阅读技术书籍，特别是关于系统设计和分布式系统的。"
        }

        response2 = await client.post(url, json=payload2)
        if response2.status_code == 200:
            data2 = response2.json()
            print(f"✅ AI 回复: {data2['response'][:100]}...")
        else:
            print(f"❌ 错误: {response2.status_code}")
            return

        await asyncio.sleep(2)

        # 测试 3: 测试记忆召回
        print("\n【测试 3】测试记忆召回...")
        payload3 = {
            "message": "根据我的背景，推荐一些适合我的学习资源。"
        }

        response3 = await client.post(url, json=payload3)
        if response3.status_code == 200:
            data3 = response3.json()
            print(f"✅ AI 回复: {data3['response']}")

            # 检查回复中是否包含相关信息
            response_text = data3['response'].lower()
            has_python = 'python' in response_text
            has_system = '系统设计' in response_text or '分布式' in response_text or 'system' in response_text
            has_shanghai = '上海' in response_text

            print("\n【记忆召回验证】")
            print(f"  - 提到 Python: {'✅' if has_python else '❌'}")
            print(f"  - 提到系统设计/分布式: {'✅' if has_system else '❌'}")
            print(f"  - 提到上海: {'✅' if has_shanghai else '❌'}")

            if has_python or has_system:
                print("\n🎉 记忆功能正常工作！AI 能够召回之前的对话信息。")
            else:
                print("\n⚠️  记忆召回不明显，可能需要更多对话来积累长期记忆。")
        else:
            print(f"❌ 错误: {response3.status_code}")

        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_memory_functionality())
