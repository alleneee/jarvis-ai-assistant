"""记忆管理模块（借鉴 mem0 的工厂模式设计）."""

from __future__ import annotations

from typing import Dict

from app.agents.memory.base import MemoryStoreBase
from app.agents.memory.in_memory import InMemoryStore
from app.agents.memory.sqlite_store import SQLiteMemoryStore
from app.config import MemoryConfig

_MEMORY_STORE_CACHE: Dict[str, MemoryStoreBase] = {}


def _build_cache_key(config: MemoryConfig) -> str:
    """构造缓存键，确保同配置返回同一个存储实例."""
    base = config.store_type
    if config.store_type == "memory":
        return f"memory:{config.max_history_length}"
    if config.store_type == "sqlite":
        return f"sqlite:{config.db_path}:{config.auto_cleanup_days}"
    return base


def create_memory_store(config: MemoryConfig) -> MemoryStoreBase:
    """
    工厂方法：根据配置创建记忆存储实例.

    设计原则（from mem0）:
    - 工厂模式：根据配置动态创建实例
    - 依赖抽象：返回抽象基类类型
    - 开闭原则：新增存储类型无需修改现有代码

    Args:
        config: 记忆管理配置

    Returns:
        记忆存储实例

    Raises:
        ValueError: 不支持的 store_type
    """
    cache_key = _build_cache_key(config)

    if cache_key in _MEMORY_STORE_CACHE:
        return _MEMORY_STORE_CACHE[cache_key]

    if config.store_type == "memory":
        store = InMemoryStore(max_history_length=config.max_history_length)
    elif config.store_type == "sqlite":
        store = SQLiteMemoryStore(
            db_path=config.db_path,
            auto_cleanup_days=config.auto_cleanup_days,
        )
    else:
        raise ValueError(f"Unsupported store_type: {config.store_type}")

    _MEMORY_STORE_CACHE[cache_key] = store
    return store


__all__ = [
    "MemoryStoreBase",
    "MemoryConfig",
    "InMemoryStore",
    "SQLiteMemoryStore",
    "create_memory_store",
]
