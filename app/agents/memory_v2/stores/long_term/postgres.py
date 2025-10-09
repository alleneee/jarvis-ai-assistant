"""PostgreSQL + pgvector 长期记忆存储实现."""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

import asyncpg

from app.agents.memory_v2.models import LongTermMemory

logger = logging.getLogger(__name__)


class PostgresLongTermStore:
    """
    PostgreSQL + pgvector 长期记忆存储.

    特点：
    - 使用 pgvector 扩展进行向量存储和语义搜索
    - 支持余弦相似度搜索
    - 支持元数据过滤
    - 追踪记忆变更历史
    """

    def __init__(
        self,
        postgres_url: str,
        embedding_dimensions: int = 1536,
        table_name: str = "long_term_memories",
        history_table: str = "memory_history",
    ):
        """
        初始化 PostgreSQL 存储.

        Args:
            postgres_url: PostgreSQL 连接 URL
            embedding_dimensions: 向量维度
            table_name: 主表名
            history_table: 历史表名
        """
        self.postgres_url = postgres_url
        self.embedding_dimensions = embedding_dimensions
        self.table_name = table_name
        self.history_table = history_table
        self._pool: Optional[asyncpg.Pool] = None

    async def initialize(self) -> None:
        """初始化数据库连接和表结构."""
        try:
            # 创建连接池
            self._pool = await asyncpg.create_pool(self.postgres_url)

            async with self._pool.acquire() as conn:
                # 启用 pgvector 扩展
                await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")

                # 创建长期记忆表
                await conn.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {self.table_name} (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        user_id TEXT NOT NULL,
                        agent_id TEXT,
                        session_id TEXT,
                        memory_text TEXT NOT NULL,
                        embedding vector({self.embedding_dimensions}) NOT NULL,
                        metadata JSONB DEFAULT '{{}}',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_deleted BOOLEAN DEFAULT FALSE
                    )
                """
                )

                # 创建索引
                await conn.execute(
                    f"""
                    CREATE INDEX IF NOT EXISTS idx_{self.table_name}_user_id
                    ON {self.table_name}(user_id)
                """
                )

                await conn.execute(
                    f"""
                    CREATE INDEX IF NOT EXISTS idx_{self.table_name}_embedding
                    ON {self.table_name}
                    USING ivfflat (embedding vector_cosine_ops)
                """
                )

                # 创建历史表
                await conn.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {self.history_table} (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        memory_id UUID REFERENCES {self.table_name}(id),
                        old_text TEXT,
                        new_text TEXT,
                        event TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """
                )

            logger.info("PostgreSQL long-term memory store initialized")

        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL store: {e}")
            raise

    async def add(
        self,
        user_id: str,
        memory_text: str,
        embedding: list[float],
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> UUID:
        """
        添加长期记忆.

        Args:
            user_id: 用户 ID
            memory_text: 记忆文本
            embedding: 向量表示
            agent_id: Agent ID（可选）
            session_id: 会话 ID（可选）
            metadata: 元数据（可选）

        Returns:
            记忆 ID
        """
        if not self._pool:
            await self.initialize()

        memory_id = uuid4()
        metadata_json = json.dumps(metadata or {})
        # 将向量列表转换为 PostgreSQL vector 格式的字符串
        embedding_str = f"[{','.join(map(str, embedding))}]"

        async with self._pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {self.table_name}
                (id, user_id, agent_id, session_id, memory_text, embedding, metadata)
                VALUES ($1, $2, $3, $4, $5, $6::vector, $7::jsonb)
            """,
                memory_id,
                user_id,
                agent_id,
                session_id,
                memory_text,
                embedding_str,
                metadata_json,
            )

            # 记录历史
            await conn.execute(
                f"""
                INSERT INTO {self.history_table} (memory_id, new_text, event)
                VALUES ($1, $2, 'ADD')
            """,
                memory_id,
                memory_text,
            )

        logger.info(f"Added long-term memory: {memory_id}")
        return memory_id

    async def search(
        self,
        embedding: list[float],
        user_id: str,
        limit: int = 10,
        threshold: float = 0.7,
        agent_id: Optional[str] = None,
    ) -> list[LongTermMemory]:
        """
        语义搜索长期记忆.

        Args:
            embedding: 查询向量
            user_id: 用户 ID
            limit: 返回结果数量
            threshold: 相似度阈值（0-1）
            agent_id: Agent ID 过滤（可选）

        Returns:
            相似记忆列表（按相似度降序）
        """
        if not self._pool:
            await self.initialize()

        # 将向量列表转换为 PostgreSQL vector 格式的字符串
        embedding_str = f"[{','.join(map(str, embedding))}]"

        query = f"""
            SELECT
                id, user_id, agent_id, session_id, memory_text,
                metadata, created_at, updated_at, is_deleted,
                1 - (embedding <=> $1::vector) AS score
            FROM {self.table_name}
            WHERE user_id = $2
              AND is_deleted = FALSE
              AND 1 - (embedding <=> $1::vector) >= $3
        """

        params = [embedding_str, user_id, threshold]

        if agent_id:
            query += " AND agent_id = $4"
            params.append(agent_id)

        query += f" ORDER BY score DESC LIMIT ${len(params) + 1}"
        params.append(limit)

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        memories = []
        for row in rows:
            memories.append(
                LongTermMemory(
                    id=row["id"],
                    user_id=row["user_id"],
                    agent_id=row["agent_id"],
                    session_id=row["session_id"],
                    memory_text=row["memory_text"],
                    metadata=row["metadata"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    is_deleted=row["is_deleted"],
                    score=float(row["score"]),
                )
            )

        logger.info(f"Found {len(memories)} similar memories")
        return memories

    async def update(
        self,
        memory_id: UUID,
        memory_text: str,
        embedding: list[float],
    ) -> None:
        """
        更新长期记忆.

        Args:
            memory_id: 记忆 ID
            memory_text: 新的记忆文本
            embedding: 新的向量表示
        """
        if not self._pool:
            await self.initialize()

        # 将向量列表转换为 PostgreSQL vector 格式的字符串
        embedding_str = f"[{','.join(map(str, embedding))}]"

        async with self._pool.acquire() as conn:
            # 获取旧文本
            old_row = await conn.fetchrow(
                f"SELECT memory_text FROM {self.table_name} WHERE id = $1",
                memory_id,
            )

            if not old_row:
                raise ValueError(f"Memory {memory_id} not found")

            old_text = old_row["memory_text"]

            # 更新记忆
            await conn.execute(
                f"""
                UPDATE {self.table_name}
                SET memory_text = $2,
                    embedding = $3::vector,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = $1
            """,
                memory_id,
                memory_text,
                embedding_str,
            )

            # 记录历史
            await conn.execute(
                f"""
                INSERT INTO {self.history_table}
                (memory_id, old_text, new_text, event)
                VALUES ($1, $2, $3, 'UPDATE')
            """,
                memory_id,
                old_text,
                memory_text,
            )

        logger.info(f"Updated memory: {memory_id}")

    async def delete(self, memory_id: UUID, soft: bool = True) -> None:
        """
        删除长期记忆.

        Args:
            memory_id: 记忆 ID
            soft: 是否软删除（标记为已删除而非物理删除）
        """
        if not self._pool:
            await self.initialize()

        async with self._pool.acquire() as conn:
            if soft:
                # 软删除
                await conn.execute(
                    f"""
                    UPDATE {self.table_name}
                    SET is_deleted = TRUE, updated_at = CURRENT_TIMESTAMP
                    WHERE id = $1
                """,
                    memory_id,
                )
            else:
                # 硬删除
                await conn.execute(
                    f"DELETE FROM {self.table_name} WHERE id = $1",
                    memory_id,
                )

            # 记录历史
            await conn.execute(
                f"""
                INSERT INTO {self.history_table} (memory_id, event)
                VALUES ($1, 'DELETE')
            """,
                memory_id,
            )

        logger.info(f"Deleted memory: {memory_id} (soft={soft})")

    async def get_all(
        self,
        user_id: str,
        limit: int = 100,
        include_deleted: bool = False,
    ) -> list[LongTermMemory]:
        """
        获取用户的所有长期记忆.

        Args:
            user_id: 用户 ID
            limit: 返回数量限制
            include_deleted: 是否包含已删除的记忆

        Returns:
            记忆列表
        """
        if not self._pool:
            await self.initialize()

        query = f"""
            SELECT
                id, user_id, agent_id, session_id, memory_text,
                metadata, created_at, updated_at, is_deleted
            FROM {self.table_name}
            WHERE user_id = $1
        """

        if not include_deleted:
            query += " AND is_deleted = FALSE"

        query += " ORDER BY created_at DESC LIMIT $2"

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, user_id, limit)

        memories = []
        for row in rows:
            memories.append(
                LongTermMemory(
                    id=row["id"],
                    user_id=row["user_id"],
                    agent_id=row["agent_id"],
                    session_id=row["session_id"],
                    memory_text=row["memory_text"],
                    metadata=row["metadata"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    is_deleted=row["is_deleted"],
                )
            )

        return memories

    async def cleanup(self) -> None:
        """清理资源（关闭连接池）."""
        if self._pool:
            await self._pool.close()
            self._pool = None
            logger.info("PostgreSQL connection pool closed")
