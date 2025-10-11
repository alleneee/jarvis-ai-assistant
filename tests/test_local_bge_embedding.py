"""测试本地 BGE Embedding 功能."""

import asyncio

import pytest

from app.core.embeddings import LocalBGEEmbeddings


@pytest.mark.asyncio
async def test_local_bge_single_embedding():
    """测试单个文本的 embedding 生成."""
    # 初始化本地 BGE 模型
    embedder = LocalBGEEmbeddings(
        model_path="models/bge",
        device="cpu",
        normalize_embeddings=True,
    )

    # 测试文本
    text = "这是一个测试句子，用来验证 BGE 模型的 embedding 功能。"

    # 生成 embedding
    embedding = await embedder.embed(text)

    # 验证结果
    assert isinstance(embedding, list)
    assert len(embedding) == 768  # BGE-base-zh-v1.5 的向量维度
    assert all(isinstance(x, float) for x in embedding)

    # 如果归一化了，向量长度应该接近 1
    import math

    vector_length = math.sqrt(sum(x * x for x in embedding))
    assert abs(vector_length - 1.0) < 0.01  # 允许小误差

    print(f"✅ 单个文本 embedding 测试通过")
    print(f"   - 文本: {text[:30]}...")
    print(f"   - 向量维度: {len(embedding)}")
    print(f"   - 向量长度: {vector_length:.4f}")


@pytest.mark.asyncio
async def test_local_bge_batch_embedding():
    """测试批量文本的 embedding 生成."""
    embedder = LocalBGEEmbeddings(
        model_path="models/bge",
        device="cpu",
    )

    # 测试多个文本
    texts = [
        "人工智能是计算机科学的一个分支。",
        "机器学习是人工智能的核心技术之一。",
        "深度学习在图像识别领域取得了突破性进展。",
        "自然语言处理技术让机器能够理解人类语言。",
    ]

    # 批量生成 embeddings
    embeddings = await embedder.embed_batch(texts)

    # 验证结果
    assert isinstance(embeddings, list)
    assert len(embeddings) == len(texts)
    assert all(len(emb) == 768 for emb in embeddings)

    print(f"✅ 批量 embedding 测试通过")
    print(f"   - 文本数量: {len(texts)}")
    print(f"   - 每个向量维度: {len(embeddings[0])}")


@pytest.mark.asyncio
async def test_embedding_similarity():
    """测试语义相似度计算."""
    embedder = LocalBGEEmbeddings(
        model_path="models/bge",
        device="cpu",
        normalize_embeddings=True,
    )

    # 相似的文本对
    text1 = "我喜欢吃苹果"
    text2 = "我爱吃水果"
    text3 = "今天天气很好"  # 不相关的文本

    # 生成 embeddings
    emb1 = await embedder.embed(text1)
    emb2 = await embedder.embed(text2)
    emb3 = await embedder.embed(text3)

    # 计算余弦相似度
    def cosine_similarity(vec1, vec2):
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        return dot_product  # 已归一化，点积就是余弦相似度

    sim_12 = cosine_similarity(emb1, emb2)
    sim_13 = cosine_similarity(emb1, emb3)

    # 相似文本的相似度应该更高
    assert sim_12 > sim_13

    print(f"✅ 语义相似度测试通过")
    print(f"   - '{text1}' vs '{text2}': {sim_12:.4f}")
    print(f"   - '{text1}' vs '{text3}': {sim_13:.4f}")
    print(f"   - 相似文本相似度更高: {sim_12 > sim_13}")


@pytest.mark.asyncio
async def test_embedding_performance():
    """测试 embedding 性能."""
    import time

    embedder = LocalBGEEmbeddings(
        model_path="models/bge",
        device="cpu",
    )

    # 测试单个文本的性能
    text = "性能测试文本" * 10  # 重复以增加文本长度
    start_time = time.time()
    await embedder.embed(text)
    single_time = time.time() - start_time

    # 测试批量文本的性能
    texts = ["测试文本" * 5 for _ in range(10)]
    start_time = time.time()
    await embedder.embed_batch(texts)
    batch_time = time.time() - start_time

    print(f"✅ 性能测试完成")
    print(f"   - 单个文本: {single_time:.3f}s")
    print(f"   - 批量 10 个文本: {batch_time:.3f}s")
    print(f"   - 平均每个: {batch_time / 10:.3f}s")


if __name__ == "__main__":
    """直接运行测试（不使用 pytest）."""
    print("=" * 60)
    print("开始测试本地 BGE Embedding 功能")
    print("=" * 60)

    async def run_all_tests():
        await test_local_bge_single_embedding()
        print()
        await test_local_bge_batch_embedding()
        print()
        await test_embedding_similarity()
        print()
        await test_embedding_performance()
        print()
        print("=" * 60)
        print("所有测试完成！")
        print("=" * 60)

    asyncio.run(run_all_tests())
