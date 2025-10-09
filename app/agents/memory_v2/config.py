"""记忆系统配置."""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class MemoryV2Config(BaseSettings):
    """记忆系统 V2 配置（多维度记忆管理）."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 短期记忆配置
    short_term_type: str = Field(
        default="memory",
        description="短期记忆类型: memory (内存), redis (Redis)",
    )
    short_term_max_messages: int = Field(
        default=20,
        ge=5,
        le=100,
        description="短期记忆保留的最大消息数",
    )

    # Redis 配置（当 short_term_type='redis' 时使用）
    redis_url: Optional[str] = Field(
        default=None,
        description="Redis 连接 URL (e.g., redis://localhost:6379/0)",
    )
    redis_ttl: int = Field(
        default=3600,
        ge=60,
        description="Redis 消息 TTL（秒）",
    )

    # 长期记忆配置
    postgres_url: str = Field(
        default="postgresql://localhost:5432/jarvis",
        description="PostgreSQL 连接 URL (需要安装 pgvector 扩展)",
    )

    # Embedding 配置
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="Embedding 模型名称",
    )
    embedding_dimensions: int = Field(
        default=1536,
        description="Embedding 向量维度",
    )

    # 事实抽取配置
    enable_fact_extraction: bool = Field(
        default=True,
        description="是否启用 LLM 事实抽取（提取到长期记忆）",
    )
    extraction_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="记忆相似度阈值，超过则考虑更新而非新增",
    )
    max_facts_per_conversation: int = Field(
        default=10,
        ge=1,
        le=50,
        description="每次对话最多提取的事实数量",
    )

    # 长期记忆检索配置
    long_term_search_limit: int = Field(
        default=5,
        ge=1,
        le=20,
        description="长期记忆检索时返回的最大结果数",
    )

    # 表名配置
    long_term_table: str = Field(
        default="long_term_memories",
        description="长期记忆表名",
    )
    history_table: str = Field(
        default="memory_history",
        description="记忆历史表名",
    )
