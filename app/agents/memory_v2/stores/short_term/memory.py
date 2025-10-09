"""内存短期记忆存储实现."""

import logging
from collections import deque
from datetime import datetime
from typing import Optional

from app.agents.memory_v2.models import Message

logger = logging.getLogger(__name__)


class InMemoryShortTermStore:
    """
    内存短期记忆存储.

    特点：
    - 使用 deque 实现固定长度的消息队列
    - 按用户 ID 隔离存储
    - 自动淘汰最旧的消息
    """

    def __init__(self, max_messages: int = 20):
        """
        初始化内存短期存储.

        Args:
            max_messages: 每个用户保留的最大消息数
        """
        self.max_messages = max_messages
        self._storage: dict[str, deque[Message]] = {}

    async def add_messages(
        self,
        user_id: str,
        messages: list[dict[str, str]],
    ) -> int:
        """
        添加消息到短期记忆.

        Args:
            user_id: 用户 ID
            messages: 消息列表 [{"role": "user", "content": "..."}]

        Returns:
            添加的消息数量
        """
        if user_id not in self._storage:
            self._storage[user_id] = deque(maxlen=self.max_messages)

        added_count = 0
        for msg_dict in messages:
            try:
                # 转换为 Message 模型
                msg = Message(
                    role=msg_dict.get("role", "user"),
                    content=msg_dict.get("content", ""),
                    timestamp=msg_dict.get("timestamp", datetime.utcnow()),
                    metadata=msg_dict.get("metadata", {}),
                )

                self._storage[user_id].append(msg)
                added_count += 1

            except Exception as e:
                logger.error(f"Failed to add message: {e}")
                continue

        logger.info(
            f"Added {added_count} messages to short-term memory for user {user_id}"
        )
        return added_count

    async def get_recent(
        self,
        user_id: str,
        limit: Optional[int] = None,
    ) -> list[Message]:
        """
        获取最近的消息.

        Args:
            user_id: 用户 ID
            limit: 返回消息数量限制（None 表示全部）

        Returns:
            消息列表（按时间顺序）
        """
        if user_id not in self._storage:
            return []

        messages = list(self._storage[user_id])

        if limit:
            messages = messages[-limit:]

        return messages

    async def get_recent_as_dicts(
        self,
        user_id: str,
        limit: Optional[int] = None,
    ) -> list[dict[str, str]]:
        """
        获取最近的消息（字典格式）.

        Args:
            user_id: 用户 ID
            limit: 返回消息数量限制

        Returns:
            消息字典列表
        """
        messages = await self.get_recent(user_id, limit)
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

    async def clear(self, user_id: str) -> None:
        """
        清空用户的短期记忆.

        Args:
            user_id: 用户 ID
        """
        if user_id in self._storage:
            self._storage[user_id].clear()
            logger.info(f"Cleared short-term memory for user {user_id}")

    async def count(self, user_id: str) -> int:
        """
        获取用户的消息数量.

        Args:
            user_id: 用户 ID

        Returns:
            消息数量
        """
        if user_id not in self._storage:
            return 0
        return len(self._storage[user_id])

    async def cleanup(self) -> None:
        """清理所有短期记忆."""
        self._storage.clear()
        logger.info("Cleaned up all short-term memory")
