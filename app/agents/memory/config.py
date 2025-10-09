"""记忆管理配置类."""

from pydantic import BaseModel, Field
from typing import Optional


class MemoryConfig(BaseModel):
    """记忆管理配置（借鉴 mem0 的配置设计）."""

    # 存储类型
    store_type: str = Field(
        default="memory",
        description="存储类型: memory (内存模式), sqlite (持久化)",
    )

    # SQLite 配置
    db_path: str = Field(
        default=".data/chat_history.db",
        description="SQLite 数据库路径（仅 store_type=sqlite 时有效）",
    )

    # 内存配置
    max_history_length: int = Field(
        default=10,
        ge=1,
        le=100,
        description="内存中保留的最大历史轮数",
    )

    # 会话配置
    session_id: Optional[str] = Field(
        default=None,
        description="会话 ID（未指定时自动生成）",
    )

    user_id: Optional[str] = Field(
        default=None,
        description="用户 ID（可选）",
    )

    # 自动清理
    auto_cleanup_days: int = Field(
        default=30,
        ge=1,
        description="自动清理 N 天前的历史记录",
    )
