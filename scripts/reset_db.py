"""重置 Memory V2 数据库表."""

import asyncio

import asyncpg


async def reset_tables():
    """删除并重建记忆表."""
    conn = await asyncpg.connect("postgresql://niko@localhost:5432/jarvis")

    try:
        # 删除旧表
        await conn.execute("DROP TABLE IF EXISTS memory_history CASCADE")
        await conn.execute("DROP TABLE IF EXISTS long_term_memories CASCADE")
        print("✅ 旧表已删除")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(reset_tables())
