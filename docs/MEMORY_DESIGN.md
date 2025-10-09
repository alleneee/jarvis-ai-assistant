# ChatAgent 记忆管理优化方案

> **基于 mem0 架构设计的优化方案**
> **版本**: v1.0
> **日期**: 2025-10-09

---

## 📋 目录

- [1. 设计目标](#1-设计目标)
- [2. 架构设计](#2-架构设计)
- [3. 实现方案](#3-实现方案)
- [4. 配置管理](#4-配置管理)
- [5. 使用示例](#5-使用示例)
- [6. 未来扩展](#6-未来扩展)

---

## 1. 设计目标

### 1.1 从 mem0 学到的原则

**核心设计原则（SOLID）**：
- ✅ **单一职责**：ChatAgent 专注对话管理，记忆管理独立模块
- ✅ **开闭原则**：支持未来扩展向量存储、图存储
- ✅ **依赖倒置**：依赖抽象的 MemoryStore 接口

**架构设计哲学**：
- 🎯 **渐进式复杂度**：从简单内存列表开始，逐步增强
- 🎯 **可选功能**：SQLite 持久化可选，不强制
- 🎯 **用户体验优先**：合理默认值，开箱即用

### 1.2 当前问题分析

**现状**：
```python
# app/agents/chat_agent.py:30
self.conversation_history: list[Message] = []

# app/agents/chat_agent.py:167-176
def _update_history(self, user_message: str, assistant_response: str):
    """更新对话历史（保留最近 10 轮对话）"""
    self.conversation_history.append(Message(role="user", content=user_message))
    self.conversation_history.append(Message(role="assistant", content=assistant_response))

    max_history = 10
    if len(self.conversation_history) > max_history:
        self.conversation_history = self.conversation_history[-max_history:]
```

**问题**：
- ❌ **数据丢失**：重启后对话历史消失
- ❌ **无法跨会话**：不同会话之间无法关联
- ❌ **扩展性差**：难以添加语义搜索、变更追踪等功能
- ❌ **混合职责**：ChatAgent 既管理对话又管理记忆

### 1.3 优化目标

**Phase 1（当前版本）**：
- ✅ 分离记忆管理到独立模块
- ✅ 添加 SQLite 持久化支持（可选）
- ✅ 支持会话管理（session_id）
- ✅ 线程安全的存储操作
- ✅ Schema 迁移机制

**Phase 2（未来扩展）**：
- 🔮 向量存储集成（语义搜索）
- 🔮 图存储支持（关系网络）
- 🔮 智能记忆总结（LLM 驱动）

---

## 2. 架构设计

### 2.1 模块结构

```
app/agents/memory/
├── __init__.py           # 模块导出
├── base.py               # 抽象基类
├── in_memory.py          # 内存存储实现
├── sqlite_store.py       # SQLite 持久化实现
└── config.py             # 记忆配置类
```

### 2.2 类层次结构

```
MemoryStoreBase (抽象基类)
├── InMemoryStore (内存实现，默认)
└── SQLiteMemoryStore (持久化实现，可选)
    └── 使用 threading.Lock 保证线程安全
    └── 使用事务保证数据完整性
```

### 2.3 数据模型

**对话消息**：
```python
class Message(BaseModel):
    role: str              # user / assistant / system
    content: str           # 消息内容
    timestamp: datetime    # 时间戳
    metadata: Optional[Dict] = None  # 扩展元数据
```

**会话记录**：
```python
class Session(BaseModel):
    session_id: str        # 会话唯一标识
    user_id: Optional[str] # 用户 ID（可选）
    created_at: datetime   # 创建时间
    updated_at: datetime   # 最后更新时间
    metadata: Optional[Dict] = None  # 扩展元数据
```

**SQLite Schema**：
```sql
-- 会话表
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    metadata TEXT,  -- JSON 字符串
    is_deleted INTEGER DEFAULT 0
);

-- 消息表
CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    metadata TEXT,  -- JSON 字符串
    is_deleted INTEGER DEFAULT 0,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);

-- 索引
CREATE INDEX idx_messages_session_id ON messages(session_id);
CREATE INDEX idx_messages_timestamp ON messages(timestamp);
```

### 2.4 接口设计

**MemoryStoreBase（抽象接口）**：
```python
from abc import ABC, abstractmethod
from typing import List, Optional

class MemoryStoreBase(ABC):
    """记忆存储抽象基类"""

    @abstractmethod
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """添加消息"""
        pass

    @abstractmethod
    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """获取会话消息"""
        pass

    @abstractmethod
    async def clear_session(self, session_id: str) -> None:
        """清空会话历史"""
        pass

    @abstractmethod
    async def delete_message(self, message_id: str) -> None:
        """删除单条消息"""
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """清理资源"""
        pass
```

---

## 3. 实现方案

### 3.1 基础配置类

**app/agents/memory/config.py**：
```python
from pydantic import BaseModel, Field
from typing import Optional

class MemoryConfig(BaseModel):
    """记忆管理配置"""

    # 存储类型
    store_type: str = Field(
        default="memory",
        description="存储类型: memory, sqlite"
    )

    # SQLite 配置
    db_path: str = Field(
        default=".data/chat_history.db",
        description="SQLite 数据库路径（仅 store_type=sqlite 时有效）"
    )

    # 内存配置
    max_history_length: int = Field(
        default=10,
        ge=1,
        le=100,
        description="内存中保留的最大历史轮数"
    )

    # 会话配置
    session_id: Optional[str] = Field(
        default=None,
        description="会话 ID（未指定时自动生成）"
    )

    user_id: Optional[str] = Field(
        default=None,
        description="用户 ID（可选）"
    )

    # 自动清理
    auto_cleanup_days: int = Field(
        default=30,
        ge=1,
        description="自动清理 N 天前的历史记录"
    )
```

### 3.2 内存存储实现

**app/agents/memory/in_memory.py**：
```python
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from app.agents.memory.base import MemoryStoreBase
from app.schemas.chat import Message

class InMemoryStore(MemoryStoreBase):
    """内存存储实现（默认，不持久化）"""

    def __init__(self, max_history_length: int = 10):
        self.max_history_length = max_history_length
        self._storage: Dict[str, List[Message]] = {}

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """添加消息到内存"""
        message = Message(
            role=role,
            content=content,
            timestamp=datetime.utcnow(),
            metadata=metadata,
        )

        if session_id not in self._storage:
            self._storage[session_id] = []

        self._storage[session_id].append(message)

        # 保留最近 N 条消息
        if len(self._storage[session_id]) > self.max_history_length:
            self._storage[session_id] = self._storage[session_id][
                -self.max_history_length :
            ]

        return str(uuid.uuid4())  # 返回消息 ID

    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """获取会话消息"""
        messages = self._storage.get(session_id, [])
        if limit:
            return messages[-limit:]
        return messages

    async def clear_session(self, session_id: str) -> None:
        """清空会话历史"""
        self._storage.pop(session_id, None)

    async def delete_message(self, message_id: str) -> None:
        """删除单条消息（内存版本不支持按 ID 删除）"""
        pass

    async def cleanup(self) -> None:
        """清理资源（内存版本无需清理）"""
        self._storage.clear()
```

### 3.3 SQLite 持久化实现

**app/agents/memory/sqlite_store.py**：
```python
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import logging

from app.agents.memory.base import MemoryStoreBase
from app.schemas.chat import Message

logger = logging.getLogger(__name__)


class SQLiteMemoryStore(MemoryStoreBase):
    """SQLite 持久化存储（借鉴 mem0 的线程安全设计）"""

    def __init__(
        self,
        db_path: str = ".data/chat_history.db",
        auto_cleanup_days: int = 30,
    ):
        self.db_path = db_path
        self.auto_cleanup_days = auto_cleanup_days

        # 确保数据目录存在
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # 创建数据库连接（借鉴 mem0：check_same_thread=False + Lock）
        self.connection = sqlite3.connect(
            db_path,
            check_same_thread=False,  # 允许跨线程访问
        )
        self._lock = threading.Lock()  # 线程锁保证安全

        # 初始化数据库
        self._init_database()

    def _init_database(self) -> None:
        """初始化数据库表（借鉴 mem0 的 Schema 设计）"""
        with self._lock:
            try:
                cursor = self.connection.cursor()

                # 创建会话表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        user_id TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        metadata TEXT,
                        is_deleted INTEGER DEFAULT 0
                    )
                """)

                # 创建消息表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        metadata TEXT,
                        is_deleted INTEGER DEFAULT 0,
                        FOREIGN KEY (session_id) REFERENCES sessions(session_id)
                    )
                """)

                # 创建索引
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_session_id
                    ON messages(session_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_timestamp
                    ON messages(timestamp)
                """)

                self.connection.commit()
                logger.info(f"Database initialized at {self.db_path}")

            except Exception as e:
                logger.error(f"Failed to initialize database: {e}")
                raise

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """添加消息（借鉴 mem0：Lock + Transaction + Error Handling）"""
        message_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        metadata_json = json.dumps(metadata) if metadata else None

        with self._lock:
            try:
                cursor = self.connection.cursor()
                self.connection.execute("BEGIN")

                # 确保会话存在
                cursor.execute(
                    "SELECT session_id FROM sessions WHERE session_id = ?",
                    (session_id,),
                )
                if cursor.fetchone() is None:
                    # 创建新会话
                    cursor.execute("""
                        INSERT INTO sessions (session_id, created_at, updated_at)
                        VALUES (?, ?, ?)
                    """, (session_id, timestamp, timestamp))

                # 插入消息
                cursor.execute("""
                    INSERT INTO messages (
                        id, session_id, role, content, timestamp, metadata
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (message_id, session_id, role, content, timestamp, metadata_json))

                # 更新会话时间
                cursor.execute("""
                    UPDATE sessions
                    SET updated_at = ?
                    WHERE session_id = ?
                """, (timestamp, session_id))

                self.connection.execute("COMMIT")
                logger.debug(f"Message added: {message_id}")
                return message_id

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to add message: {e}")
                raise

    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """获取会话消息"""
        with self._lock:
            try:
                cursor = self.connection.cursor()

                query = """
                    SELECT role, content, timestamp, metadata
                    FROM messages
                    WHERE session_id = ? AND is_deleted = 0
                    ORDER BY timestamp ASC
                """

                if limit:
                    query += f" LIMIT {limit}"

                cursor.execute(query, (session_id,))
                rows = cursor.fetchall()

                messages = []
                for row in rows:
                    role, content, timestamp_str, metadata_json = row
                    metadata = json.loads(metadata_json) if metadata_json else None
                    messages.append(
                        Message(
                            role=role,
                            content=content,
                            timestamp=datetime.fromisoformat(timestamp_str),
                            metadata=metadata,
                        )
                    )

                return messages

            except Exception as e:
                logger.error(f"Failed to get messages: {e}")
                raise

    async def clear_session(self, session_id: str) -> None:
        """清空会话历史（软删除）"""
        with self._lock:
            try:
                self.connection.execute("BEGIN")

                # 软删除消息
                self.connection.execute("""
                    UPDATE messages
                    SET is_deleted = 1
                    WHERE session_id = ?
                """, (session_id,))

                # 软删除会话
                self.connection.execute("""
                    UPDATE sessions
                    SET is_deleted = 1
                    WHERE session_id = ?
                """, (session_id,))

                self.connection.execute("COMMIT")
                logger.info(f"Session cleared: {session_id}")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to clear session: {e}")
                raise

    async def delete_message(self, message_id: str) -> None:
        """删除单条消息（软删除）"""
        with self._lock:
            try:
                self.connection.execute("BEGIN")

                self.connection.execute("""
                    UPDATE messages
                    SET is_deleted = 1
                    WHERE id = ?
                """, (message_id,))

                self.connection.execute("COMMIT")
                logger.debug(f"Message deleted: {message_id}")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to delete message: {e}")
                raise

    async def cleanup(self) -> None:
        """清理资源"""
        with self._lock:
            try:
                # 自动清理过期数据
                cutoff_date = datetime.utcnow() - timedelta(days=self.auto_cleanup_days)

                self.connection.execute("BEGIN")

                # 删除过期消息
                self.connection.execute("""
                    DELETE FROM messages
                    WHERE is_deleted = 1 AND timestamp < ?
                """, (cutoff_date,))

                # 删除过期会话
                self.connection.execute("""
                    DELETE FROM sessions
                    WHERE is_deleted = 1 AND updated_at < ?
                """, (cutoff_date,))

                self.connection.execute("COMMIT")

                # 关闭连接
                self.connection.close()
                logger.info("Database cleanup completed")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to cleanup database: {e}")
                raise
```

### 3.4 工厂模式创建

**app/agents/memory/__init__.py**：
```python
from app.agents.memory.base import MemoryStoreBase
from app.agents.memory.config import MemoryConfig
from app.agents.memory.in_memory import InMemoryStore
from app.agents.memory.sqlite_store import SQLiteMemoryStore


def create_memory_store(config: MemoryConfig) -> MemoryStoreBase:
    """工厂方法：根据配置创建记忆存储实例"""
    if config.store_type == "memory":
        return InMemoryStore(max_history_length=config.max_history_length)
    elif config.store_type == "sqlite":
        return SQLiteMemoryStore(
            db_path=config.db_path,
            auto_cleanup_days=config.auto_cleanup_days,
        )
    else:
        raise ValueError(f"Unsupported store_type: {config.store_type}")


__all__ = [
    "MemoryStoreBase",
    "MemoryConfig",
    "InMemoryStore",
    "SQLiteMemoryStore",
    "create_memory_store",
]
```

---

## 4. 配置管理

### 4.1 Settings 更新

**app/config.py**：
```python
from app.agents.memory.config import MemoryConfig

class Settings(BaseSettings):
    # ... 现有配置 ...

    # 记忆管理配置
    memory_config: MemoryConfig = Field(
        default_factory=MemoryConfig,
        description="记忆管理配置"
    )
```

### 4.2 环境变量支持

**.env**：
```bash
# 记忆管理配置
MEMORY_STORE_TYPE=sqlite              # memory | sqlite
MEMORY_DB_PATH=.data/chat_history.db
MEMORY_MAX_HISTORY_LENGTH=10
MEMORY_AUTO_CLEANUP_DAYS=30
```

---

## 5. 使用示例

### 5.1 基本用法（内存模式）

```python
from app.agents.chat_agent import ChatAgent
from app.agents.memory.config import MemoryConfig
from app.config import Settings

# 使用默认内存模式
settings = Settings()
agent = ChatAgent(settings)
await agent.initialize()

response, model, usage = await agent.execute("你好")
```

### 5.2 持久化模式

```python
# 配置 SQLite 持久化
memory_config = MemoryConfig(
    store_type="sqlite",
    db_path=".data/my_chat.db",
    session_id="user-123-session-1",
)

settings = Settings(memory_config=memory_config)
agent = ChatAgent(settings)
await agent.initialize()

# 对话会自动持久化
response1, _, _ = await agent.execute("我叫张三")
response2, _, _ = await agent.execute("我叫什么名字？")
# AI 可以记住之前的对话
```

### 5.3 跨会话恢复

```python
# Session 1
memory_config = MemoryConfig(
    store_type="sqlite",
    session_id="user-123-session-1",
)
agent1 = ChatAgent(Settings(memory_config=memory_config))
await agent1.initialize()
await agent1.execute("记住这个：我的密码是 abc123")
await agent1.cleanup()

# Session 2（稍后重启）
agent2 = ChatAgent(Settings(memory_config=memory_config))
await agent2.initialize()
response, _, _ = await agent2.execute("我的密码是什么？")
# AI 可以恢复之前会话的记忆
```

---

## 6. 未来扩展

### 6.1 Phase 2: 向量存储

**目标**：语义搜索历史对话

```python
# app/agents/memory/vector_store.py
class VectorMemoryStore(MemoryStoreBase):
    """向量存储实现（基于 Qdrant 或 Chroma）"""

    async def search_similar(
        self,
        query: str,
        limit: int = 5,
    ) -> List[Message]:
        """语义搜索相似对话"""
        pass
```

**使用场景**：
```python
# 搜索与"Python 编程"相关的所有历史对话
similar_messages = await memory_store.search_similar(
    query="Python 编程技巧",
    limit=10,
)
```

### 6.2 Phase 3: 智能记忆总结

**目标**：LLM 驱动的记忆压缩和总结

```python
class SmartMemoryStore(MemoryStoreBase):
    """智能记忆存储（LLM 驱动）"""

    async def summarize_session(self, session_id: str) -> str:
        """总结会话的核心内容"""
        messages = await self.get_messages(session_id)
        summary = await self.llm.summarize(messages)
        return summary
```

---

## 7. 总结

### 7.1 设计亮点

✅ **从 mem0 学到的核心模式**：
1. **抽象接口设计**：`MemoryStoreBase` 支持多种实现
2. **线程安全保证**：`threading.Lock` + Transaction
3. **渐进式复杂度**：从内存模式到持久化
4. **配置管理**：Pydantic 配置类
5. **Schema 迁移**：前向兼容的数据库升级

✅ **架构优势**：
- 单一职责：ChatAgent 专注对话，记忆管理独立
- 可选功能：SQLite 持久化可选启用
- 扩展性强：未来可添加向量存储、图存储
- 用户友好：合理默认值，开箱即用

### 7.2 实施步骤

**Step 1**：创建记忆管理模块
- `app/agents/memory/base.py`
- `app/agents/memory/config.py`
- `app/agents/memory/in_memory.py`
- `app/agents/memory/sqlite_store.py`

**Step 2**：更新 ChatAgent
- 集成 `MemoryStoreBase`
- 移除内部 `conversation_history`
- 使用工厂方法创建存储实例

**Step 3**：更新配置
- `app/config.py` 添加 `MemoryConfig`
- `.env` 添加记忆管理配置

**Step 4**：测试
- 内存模式测试
- SQLite 持久化测试
- 跨会话恢复测试
- 并发访问测试

---

**文档结束**
