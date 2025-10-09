"""记忆管理器 - 统一接口."""

import logging
from typing import Any, Optional
from uuid import UUID

from app.agents.memory_v2.config import MemoryV2Config
from app.agents.memory_v2.extractors import LLMFactExtractor
from app.agents.memory_v2.models import (
    LongTermMemory,
    MemoryAddResult,
    MemoryContext,
    Message,
)
from app.agents.memory_v2.stores.long_term import PostgresLongTermStore
from app.agents.memory_v2.stores.short_term import InMemoryShortTermStore

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    统一的记忆管理接口（借鉴 mem0 设计）.

    功能：
    1. 短期记忆：最近对话上下文
    2. 长期记忆：重要事实和知识（语义搜索）
    3. LLM 事实抽取：自动从对话中提取关键信息
    4. 记忆操作：ADD / UPDATE / DELETE
    """

    def __init__(
        self,
        config: MemoryV2Config,
        llm_client: Any,
        embedding_model: Any,
    ):
        """
        初始化记忆管理器.

        Args:
            config: 记忆配置
            llm_client: LLM 客户端（用于事实抽取）
            embedding_model: Embedding 模型（用于向量化）
        """
        self.config = config
        self.llm_client = llm_client
        self.embedding_model = embedding_model

        # 初始化短期记忆存储
        if config.short_term_type == "memory":
            self.short_term = InMemoryShortTermStore(
                max_messages=config.short_term_max_messages
            )
        else:
            raise ValueError(
                f"Unsupported short_term_type: {config.short_term_type}. "
                "Currently only 'memory' is implemented."
            )

        # 初始化长期记忆存储
        self.long_term = PostgresLongTermStore(
            postgres_url=config.postgres_url,
            embedding_dimensions=config.embedding_dimensions,
            table_name=config.long_term_table,
            history_table=config.history_table,
        )

        # 初始化事实抽取器
        self.extractor = LLMFactExtractor(llm_client)

        self._initialized = False

    async def initialize(self) -> None:
        """初始化（创建数据库表等）."""
        if not self._initialized:
            await self.long_term.initialize()
            self._initialized = True
            logger.info("MemoryManager initialized")

    async def add(
        self,
        messages: list[dict[str, str]],
        user_id: str,
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        extract_facts: bool = True,
    ) -> MemoryAddResult:
        """
        添加消息到记忆系统.

        Args:
            messages: 对话消息列表 [{"role": "user", "content": "..."}]
            user_id: 用户 ID
            agent_id: Agent ID（可选）
            session_id: 会话 ID（可选）
            extract_facts: 是否提取事实到长期记忆

        Returns:
            添加结果（包含短期和长期记忆）
        """
        if not self._initialized:
            await self.initialize()

        result = MemoryAddResult()

        # 1. 添加到短期记忆
        short_term_count = await self.short_term.add_messages(user_id, messages)
        result.short_term_added = short_term_count

        # 2. 提取事实到长期记忆（如果启用）
        if extract_facts and self.config.enable_fact_extraction:
            try:
                # 提取事实
                facts = await self.extractor.extract_facts(
                    messages,
                    max_facts=self.config.max_facts_per_conversation,
                )

                result.facts_extracted = [fact.text for fact in facts]

                # 处理每个事实
                for fact in facts:
                    # 搜索相似的长期记忆
                    fact_embedding = await self._embed(fact.text)
                    similar_memories = await self.long_term.search(
                        embedding=fact_embedding,
                        user_id=user_id,
                        limit=5,
                        threshold=self.config.extraction_threshold,
                        agent_id=agent_id,
                    )

                    # 转换为字典格式
                    similar_dicts = [
                        {
                            "id": mem.id,
                            "memory_text": mem.memory_text,
                            "score": mem.score,
                        }
                        for mem in similar_memories
                    ]

                    # 决定操作
                    action = await self.extractor.decide_action(
                        new_fact=fact.text,
                        existing_memories=similar_dicts,
                    )

                    # 执行操作
                    if action.type == "ADD":
                        memory_id = await self.long_term.add(
                            user_id=user_id,
                            memory_text=action.text or fact.text,
                            embedding=fact_embedding,
                            agent_id=agent_id,
                            session_id=session_id,
                        )
                        result.long_term_results.append(
                            {
                                "id": str(memory_id),
                                "text": action.text or fact.text,
                                "event": "ADD",
                                "reason": action.reason,
                            }
                        )

                    elif action.type == "UPDATE" and action.memory_id:
                        update_embedding = await self._embed(action.text)
                        await self.long_term.update(
                            memory_id=action.memory_id,
                            memory_text=action.text,
                            embedding=update_embedding,
                        )
                        result.long_term_results.append(
                            {
                                "id": str(action.memory_id),
                                "text": action.text,
                                "event": "UPDATE",
                                "reason": action.reason,
                            }
                        )

                    elif action.type == "DELETE" and action.memory_id:
                        await self.long_term.delete(
                            memory_id=action.memory_id,
                            soft=True,
                        )
                        result.long_term_results.append(
                            {
                                "id": str(action.memory_id),
                                "event": "DELETE",
                                "reason": action.reason,
                            }
                        )

                    # NONE: 不做任何操作

                logger.info(
                    f"Processed {len(facts)} facts, "
                    f"resulted in {len(result.long_term_results)} operations"
                )

            except Exception as e:
                logger.error(f"Failed to extract/process facts: {e}")

        return result

    async def search(
        self,
        query: str,
        user_id: str,
        memory_type: str = "long_term",
        limit: int = 10,
        threshold: float = 0.7,
    ) -> list[LongTermMemory] | list[Message]:
        """
        搜索记忆.

        Args:
            query: 查询文本
            user_id: 用户 ID
            memory_type: 记忆类型 (short_term / long_term)
            limit: 返回数量限制
            threshold: 相似度阈值（仅长期记忆）

        Returns:
            记忆列表
        """
        if not self._initialized:
            await self.initialize()

        if memory_type == "short_term":
            return await self.short_term.get_recent(user_id, limit)

        elif memory_type == "long_term":
            query_embedding = await self._embed(query)
            return await self.long_term.search(
                embedding=query_embedding,
                user_id=user_id,
                limit=limit,
                threshold=threshold,
            )

        else:
            raise ValueError(f"Invalid memory_type: {memory_type}")

    async def get_context(
        self,
        user_id: str,
        current_query: Optional[str] = None,
        include_short: bool = True,
        include_long: bool = True,
        short_term_limit: int = 10,
        long_term_limit: int = 5,
    ) -> MemoryContext:
        """
        获取完整的记忆上下文（用于 Agent）.

        Args:
            user_id: 用户 ID
            current_query: 当前查询（用于检索相关长期记忆）
            include_short: 是否包含短期记忆
            include_long: 是否包含长期记忆
            short_term_limit: 短期记忆数量
            long_term_limit: 长期记忆数量

        Returns:
            记忆上下文
        """
        if not self._initialized:
            await self.initialize()

        context = MemoryContext()

        # 获取短期记忆
        if include_short:
            context.short_term = await self.short_term.get_recent(
                user_id, short_term_limit
            )

        # 获取长期记忆
        if include_long:
            # 构建查询文本
            if current_query:
                query_text = current_query
            elif context.short_term:
                # 使用最近的对话作为查询
                query_text = " ".join(
                    [msg.content for msg in context.short_term[-3:]]
                )
            else:
                query_text = None

            if query_text:
                context.long_term = await self.search(
                    query=query_text,
                    user_id=user_id,
                    memory_type="long_term",
                    limit=long_term_limit,
                )

        return context

    async def get_all_long_term(
        self,
        user_id: str,
        limit: int = 100,
    ) -> list[LongTermMemory]:
        """
        获取用户的所有长期记忆.

        Args:
            user_id: 用户 ID
            limit: 返回数量限制

        Returns:
            长期记忆列表
        """
        if not self._initialized:
            await self.initialize()

        return await self.long_term.get_all(user_id, limit)

    async def delete_long_term(
        self,
        memory_id: UUID,
        soft: bool = True,
    ) -> None:
        """
        删除长期记忆.

        Args:
            memory_id: 记忆 ID
            soft: 是否软删除
        """
        if not self._initialized:
            await self.initialize()

        await self.long_term.delete(memory_id, soft)

    async def clear_short_term(self, user_id: str) -> None:
        """
        清空短期记忆.

        Args:
            user_id: 用户 ID
        """
        await self.short_term.clear(user_id)

    async def cleanup(self) -> None:
        """清理资源."""
        await self.short_term.cleanup()
        await self.long_term.cleanup()
        logger.info("MemoryManager cleaned up")

    async def _embed(self, text: str) -> list[float]:
        """
        将文本转换为向量.

        Args:
            text: 输入文本

        Returns:
            向量表示
        """
        # 这里需要根据实际的 embedding_model 接口调用
        # 假设 embedding_model 有 embed 方法
        if hasattr(self.embedding_model, "embed"):
            return await self.embedding_model.embed(text)
        else:
            raise NotImplementedError(
                "embedding_model must implement embed() method"
            )
