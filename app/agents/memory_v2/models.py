"""记忆系统数据模型."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class Message(BaseModel):
    """对话消息模型."""

    role: str = Field(..., description="角色: user, assistant, system")
    content: str = Field(..., description="消息内容")
    timestamp: datetime | None = Field(
        default_factory=datetime.utcnow,
        description="时间戳",
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="元数据")


class ShortTermMemory(BaseModel):
    """短期记忆模型."""

    messages: list[Message] = Field(default_factory=list, description="消息列表")
    user_id: str = Field(..., description="用户 ID")
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="创建时间",
    )


class LongTermMemory(BaseModel):
    """长期记忆模型."""

    id: UUID | None = Field(default=None, description="记忆 ID")
    user_id: str = Field(..., description="用户 ID")
    agent_id: str | None = Field(default=None, description="Agent ID")
    session_id: str | None = Field(default=None, description="会话 ID")
    memory_text: str = Field(..., description="记忆内容")
    embedding: list[float] | None = Field(default=None, description="向量表示")
    metadata: dict[str, Any] = Field(default_factory=dict, description="元数据")
    created_at: datetime | None = Field(default=None, description="创建时间")
    updated_at: datetime | None = Field(default=None, description="更新时间")
    is_deleted: bool = Field(default=False, description="是否已删除")
    score: float | None = Field(default=None, description="检索相似度分数")


class MemorySearchResult(BaseModel):
    """记忆搜索结果."""

    memories: list[LongTermMemory] = Field(default_factory=list, description="记忆列表")
    total: int = Field(default=0, description="总数")


class ExtractedFact(BaseModel):
    """提取的事实."""

    text: str = Field(..., description="事实文本")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    category: str | None = Field(default=None, description="分类")


class MemoryAction(BaseModel):
    """记忆操作."""

    type: str = Field(..., description="操作类型: ADD, UPDATE, DELETE, NONE")
    memory_id: UUID | None = Field(default=None, description="关联的记忆 ID")
    text: str | None = Field(default=None, description="新的记忆文本")
    reason: str | None = Field(default=None, description="操作原因")


class MemoryContext(BaseModel):
    """记忆上下文（用于 Agent）."""

    short_term: list[Message] = Field(default_factory=list, description="短期记忆（最近对话）")
    long_term: list[LongTermMemory] = Field(
        default_factory=list, description="长期记忆（相关知识）"
    )
    summary: str | None = Field(default=None, description="上下文摘要")


class MemoryAddResult(BaseModel):
    """添加记忆的结果."""

    short_term_added: int = Field(default=0, description="添加的短期记忆数量")
    long_term_results: list[dict[str, Any]] = Field(
        default_factory=list, description="长期记忆操作结果"
    )
    facts_extracted: list[str] = Field(default_factory=list, description="提取的事实列表")
