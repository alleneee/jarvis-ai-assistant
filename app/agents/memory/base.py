"""记忆存储抽象基类（借鉴 mem0 的 VectorStoreBase 设计）."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from app.schemas.chat import Message


class MemoryStoreBase(ABC):
    """
    记忆存储抽象基类.

    设计原则（from mem0）:
    - 依赖倒置：ChatAgent 依赖抽象而非具体实现
    - 里氏替换：所有实现可互相替换
    - 接口隔离：只定义必需的方法
    """

    @abstractmethod
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """
        添加消息到存储.

        Args:
            session_id: 会话 ID
            role: 消息角色（user / assistant / system）
            content: 消息内容
            metadata: 扩展元数据（可选）

        Returns:
            message_id: 消息唯一标识
        """
        pass

    @abstractmethod
    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """
        获取会话消息.

        Args:
            session_id: 会话 ID
            limit: 返回消息数量限制（可选）

        Returns:
            消息列表（按时间顺序）
        """
        pass

    @abstractmethod
    async def clear_session(self, session_id: str) -> None:
        """
        清空会话历史.

        Args:
            session_id: 会话 ID
        """
        pass

    @abstractmethod
    async def delete_message(self, message_id: str) -> None:
        """
        删除单条消息.

        Args:
            message_id: 消息 ID
        """
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """清理资源（关闭连接、释放内存等）."""
        pass
