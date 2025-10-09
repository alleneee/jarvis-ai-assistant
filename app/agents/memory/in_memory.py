"""内存存储实现（不持久化）."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from app.agents.memory.base import MemoryStoreBase
from app.schemas.chat import Message


class InMemoryStore(MemoryStoreBase):
    """
    内存存储实现（默认，不持久化）.

    设计特点:
    - 轻量级：无外部依赖，开箱即用
    - 会话隔离：不同 session_id 的消息独立存储
    - 自动截断：保留最近 N 条消息
    """

    def __init__(self, max_history_length: int = 10):
        """
        初始化内存存储.

        Args:
            max_history_length: 每个会话保留的最大消息数
        """
        self.max_history_length = max_history_length
        self._storage: Dict[str, List[Dict]] = {}

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """添加消息到内存."""
        message_id = str(uuid.uuid4())
        message_data = {
            "id": message_id,
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow(),
            "metadata": metadata,
        }

        if session_id not in self._storage:
            self._storage[session_id] = []

        self._storage[session_id].append(message_data)

        # 保留最近 N 条消息（借鉴当前 ChatAgent 的逻辑）
        if len(self._storage[session_id]) > self.max_history_length * 2:
            self._storage[session_id] = self._storage[session_id][
                -self.max_history_length * 2 :
            ]

        return message_id

    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """获取会话消息."""
        messages_data = self._storage.get(session_id, [])

        if limit:
            messages_data = messages_data[-limit:]

        # 转换为 Message 对象
        messages = [
            Message(
                role=msg["role"],
                content=msg["content"],
            )
            for msg in messages_data
        ]

        return messages

    async def clear_session(self, session_id: str) -> None:
        """清空会话历史."""
        self._storage.pop(session_id, None)

    async def delete_message(self, message_id: str) -> None:
        """删除单条消息（内存版本遍历所有会话）."""
        for session_id, messages in self._storage.items():
            self._storage[session_id] = [
                msg for msg in messages if msg["id"] != message_id
            ]

    async def cleanup(self) -> None:
        """清理资源（清空内存）."""
        self._storage.clear()
