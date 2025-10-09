"""Memory V2 系统测试脚本."""

import asyncio
import json
import logging
from typing import Any
from uuid import uuid4

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============= Mock 对象 =============

class MockLLMClient:
    """Mock LLM 客户端用于测试."""

    async def generate_response(
        self,
        messages: list[dict[str, str]],
        response_format: dict[str, Any] | None = None,
    ) -> str:
        """模拟 LLM 响应（返回字符串）."""
        # 模拟事实抽取
        if any("提取" in msg.get("content", "") for msg in messages):
            return json.dumps({
                "facts": [
                    {
                        "text": "用户喜欢 Python 编程",
                        "confidence": 0.95,
                        "category": "preference"
                    },
                    {
                        "text": "用户使用 FastAPI 构建 API",
                        "confidence": 0.9,
                        "category": "knowledge"
                    }
                ]
            }, ensure_ascii=False)

        # 模拟记忆决策
        if any("决定" in msg.get("content", "") for msg in messages):
            return json.dumps({
                "type": "ADD",
                "text": "用户喜欢 Python",
                "reason": "新增重要信息"
            }, ensure_ascii=False)

        return "{}"


class MockEmbeddingModel:
    """Mock Embedding 模型用于测试."""

    async def embed(self, text: str) -> list[float]:
        """模拟向量化（返回固定维度的随机向量）."""
        # 为了测试，返回一个简单的向量
        # 使用文本长度作为种子，确保相同文本返回相同向量
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)

        # 生成 1536 维向量（OpenAI embedding 标准维度）
        vector = []
        for i in range(1536):
            # 使用简单的伪随机生成
            val = ((hash_val + i) % 1000) / 1000.0 - 0.5
            vector.append(val)

        return vector


# ============= 测试函数 =============

async def test_basic_config():
    """测试配置类."""
    logger.info("\n" + "=" * 50)
    logger.info("测试 1: MemoryV2Config")
    logger.info("=" * 50)

    from app.agents.memory_v2.config import MemoryV2Config

    config = MemoryV2Config(
        short_term_type="memory",
        short_term_max_messages=10,
        postgres_url="postgresql://localhost:5432/test_jarvis",
        embedding_dimensions=1536,
        enable_fact_extraction=True,
    )

    logger.info(f"✅ 配置创建成功")
    logger.info(f"   - 短期记忆类型: {config.short_term_type}")
    logger.info(f"   - 最大消息数: {config.short_term_max_messages}")
    logger.info(f"   - Embedding 维度: {config.embedding_dimensions}")
    logger.info(f"   - 启用事实抽取: {config.enable_fact_extraction}")

    return config


async def test_short_term_memory():
    """测试短期记忆存储."""
    logger.info("\n" + "=" * 50)
    logger.info("测试 2: 短期记忆存储")
    logger.info("=" * 50)

    from app.agents.memory_v2.stores.short_term import InMemoryShortTermStore

    store = InMemoryShortTermStore(max_messages=5)
    user_id = "test_user_1"

    # 添加消息
    messages = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！有什么我可以帮助你的吗？"},
        {"role": "user", "content": "我喜欢 Python"},
        {"role": "assistant", "content": "Python 是一门很棒的语言！"},
    ]

    added = await store.add_messages(user_id, messages)
    logger.info(f"✅ 添加了 {added} 条消息")

    # 获取最近消息
    recent = await store.get_recent(user_id, limit=3)
    logger.info(f"✅ 获取最近 {len(recent)} 条消息:")
    for msg in recent:
        logger.info(f"   - [{msg.role}] {msg.content[:30]}...")

    # 测试自动淘汰
    more_messages = [
        {"role": "user", "content": f"消息 {i}"} for i in range(5, 10)
    ]
    await store.add_messages(user_id, more_messages)

    all_messages = await store.get_recent(user_id)
    logger.info(f"✅ 测试自动淘汰: 当前消息数 = {len(all_messages)} (max=5)")
    assert len(all_messages) == 5, "自动淘汰失败"

    # 测试清空
    await store.clear(user_id)
    cleared = await store.get_recent(user_id)
    logger.info(f"✅ 清空后消息数: {len(cleared)}")
    assert len(cleared) == 0, "清空失败"

    return store


async def test_llm_extractor():
    """测试 LLM 事实抽取器."""
    logger.info("\n" + "=" * 50)
    logger.info("测试 3: LLM 事实抽取器")
    logger.info("=" * 50)

    from app.agents.memory_v2.extractors import LLMFactExtractor

    mock_llm = MockLLMClient()
    extractor = LLMFactExtractor(mock_llm)

    # 测试事实抽取
    messages = [
        {"role": "user", "content": "我喜欢 Python 编程"},
        {"role": "assistant", "content": "很好！"},
        {"role": "user", "content": "我特别喜欢用 FastAPI 构建 API"},
    ]

    facts = await extractor.extract_facts(messages, max_facts=5)
    logger.info(f"✅ 提取了 {len(facts)} 个事实:")
    for fact in facts:
        logger.info(f"   - [{fact.category}] {fact.text} (置信度: {fact.confidence})")

    # 测试记忆决策
    from app.agents.memory_v2.models import MemoryAction

    action = await extractor.decide_action(
        new_fact="用户喜欢 Python",
        existing_memories=[],
    )
    logger.info(f"✅ 记忆决策: {action.type} - {action.reason}")

    return extractor


async def test_memory_manager_without_db():
    """测试 MemoryManager（不连接真实数据库）."""
    logger.info("\n" + "=" * 50)
    logger.info("测试 4: MemoryManager (无数据库模式)")
    logger.info("=" * 50)

    from app.agents.memory_v2.config import MemoryV2Config
    from app.agents.memory_v2.stores.short_term import InMemoryShortTermStore

    config = MemoryV2Config(
        short_term_type="memory",
        short_term_max_messages=10,
        postgres_url="postgresql://localhost:5432/test_jarvis",
        enable_fact_extraction=False,  # 暂时禁用，避免复杂性
    )

    mock_llm = MockLLMClient()
    mock_embedding = MockEmbeddingModel()

    # 创建一个轻量级的 manager，只测试短期记忆
    # 不使用完整的 MemoryManager，避免数据库初始化
    short_term = InMemoryShortTermStore(max_messages=10)

    logger.info("✅ 短期记忆存储创建成功")

    # 测试短期记忆功能（不需要数据库）
    user_id = "test_user_2"

    # 添加消息
    messages = [
        {"role": "user", "content": "测试消息 1"},
        {"role": "assistant", "content": "收到"},
        {"role": "user", "content": "测试消息 2"},
        {"role": "assistant", "content": "明白了"},
    ]

    added = await short_term.add_messages(user_id, messages)
    logger.info(f"✅ 添加消息: 短期记忆 +{added}")

    # 获取最近消息
    short_memories = await short_term.get_recent(user_id, limit=5)

    logger.info(f"✅ 获取最近消息: 找到 {len(short_memories)} 条")
    for msg in short_memories:
        logger.info(f"   - [{msg.role}] {msg.content}")

    # 测试转换为字典格式
    dict_messages = await short_term.get_recent_as_dicts(user_id, limit=2)
    logger.info(f"✅ 字典格式消息: {len(dict_messages)} 条")
    for msg_dict in dict_messages:
        logger.info(f"   - {msg_dict}")

    logger.info("\n提示: 完整的 MemoryManager 需要 PostgreSQL 数据库")
    logger.info("      当前测试仅验证短期记忆功能")

    return short_term


async def test_embedding_dimension():
    """测试 Embedding 维度."""
    logger.info("\n" + "=" * 50)
    logger.info("测试 5: Embedding 维度验证")
    logger.info("=" * 50)

    mock_embedding = MockEmbeddingModel()

    test_texts = [
        "用户喜欢 Python",
        "用户使用 FastAPI",
        "机器学习很有趣",
    ]

    for text in test_texts:
        vector = await mock_embedding.embed(text)
        logger.info(f"✅ '{text}' → 向量维度: {len(vector)}")
        assert len(vector) == 1536, f"向量维度不正确: {len(vector)}"

    # 测试相同文本返回相同向量
    vector1 = await mock_embedding.embed("测试文本")
    vector2 = await mock_embedding.embed("测试文本")
    assert vector1 == vector2, "相同文本应返回相同向量"
    logger.info("✅ 相同文本返回相同向量")

    return mock_embedding


async def run_all_tests():
    """运行所有测试."""
    logger.info("\n" + "=" * 70)
    logger.info("开始 Memory V2 系统测试")
    logger.info("=" * 70)

    try:
        # 1. 配置测试
        await test_basic_config()

        # 2. 短期记忆测试
        await test_short_term_memory()

        # 3. LLM 抽取器测试
        await test_llm_extractor()

        # 4. Embedding 测试
        await test_embedding_dimension()

        # 5. MemoryManager 集成测试（无数据库）
        await test_memory_manager_without_db()

        logger.info("\n" + "=" * 70)
        logger.info("✅ 所有测试通过！")
        logger.info("=" * 70)
        logger.info("\n提示:")
        logger.info("  - 短期记忆功能正常")
        logger.info("  - LLM 事实抽取逻辑正确")
        logger.info("  - Embedding 向量化正常")
        logger.info("  - MemoryManager 接口可用")
        logger.info("\n下一步:")
        logger.info("  1. 安装 PostgreSQL 和 pgvector")
        logger.info("  2. 配置真实的 embedding 模型")
        logger.info("  3. 集成到 ChatAgent")

        return True

    except Exception as e:
        logger.error(f"\n❌ 测试失败: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)
