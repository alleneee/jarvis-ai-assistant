"""简单的 API 测试脚本."""

import asyncio
import httpx


async def test_chat_api():
    """测试聊天 API."""
    url = "http://localhost:8000/api/v1/chat"

    # 测试数据
    payload = {
        "message": "你好，我叫张三，是一名 Python 开发工程师。"
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print("=" * 60)
            print("发送聊天请求...")
            print(f"URL: {url}")
            print(f"Payload: {payload}")
            print("=" * 60)

            response = await client.post(url, json=payload)

            print(f"\n状态码: {response.status_code}")
            print(f"响应内容: {response.text}")

            if response.status_code == 200:
                data = response.json()
                print("\n✅ 成功!")
                print(f"AI 回复: {data.get('response', 'N/A')}")
                print(f"使用模型: {data.get('model_used', 'N/A')}")
                if data.get('usage'):
                    usage = data['usage']
                    print(f"Token 使用: {usage.get('total_tokens', 'N/A')} tokens")
            else:
                print("\n❌ 错误!")
                print(f"详情: {response.json()}")

        except Exception as e:
            print(f"\n❌ 异常: {e}")


if __name__ == "__main__":
    asyncio.run(test_chat_api())
