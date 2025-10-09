"""SQLite 持久化存储实现（借鉴 mem0 的线程安全设计）."""

import json
import logging
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from app.agents.memory.base import MemoryStoreBase
from app.schemas.chat import Message

logger = logging.getLogger(__name__)


class SQLiteMemoryStore(MemoryStoreBase):
    """
    SQLite 持久化存储（借鉴 mem0 的线程安全设计）.

    设计特点（from mem0）:
    - threading.Lock: 保证线程安全
    - check_same_thread=False: 允许跨线程访问
    - BEGIN/COMMIT/ROLLBACK: 事务保证数据完整性
    - 软删除: 保留历史数据用于审计
    """

    def __init__(
        self,
        db_path: str = ".data/chat_history.db",
        auto_cleanup_days: int = 30,
    ):
        """
        初始化 SQLite 存储.

        Args:
            db_path: 数据库文件路径
            auto_cleanup_days: 自动清理 N 天前的历史记录
        """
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
        """初始化数据库表（借鉴 mem0 的 Schema 设计）."""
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
        """添加消息（借鉴 mem0：Lock + Transaction + Error Handling）."""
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
                    cursor.execute(
                        """
                        INSERT INTO sessions (session_id, created_at, updated_at)
                        VALUES (?, ?, ?)
                    """,
                        (session_id, timestamp, timestamp),
                    )

                # 插入消息
                cursor.execute(
                    """
                    INSERT INTO messages (
                        id, session_id, role, content, timestamp, metadata
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (message_id, session_id, role, content, timestamp, metadata_json),
                )

                # 更新会话时间
                cursor.execute(
                    """
                    UPDATE sessions
                    SET updated_at = ?
                    WHERE session_id = ?
                """,
                    (timestamp, session_id),
                )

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
        """获取会话消息."""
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
                    role, content, _timestamp_str, metadata_json = row
                    # metadata = json.loads(metadata_json) if metadata_json else None
                    messages.append(
                        Message(
                            role=role,
                            content=content,
                        )
                    )

                return messages

            except Exception as e:
                logger.error(f"Failed to get messages: {e}")
                raise

    async def clear_session(self, session_id: str) -> None:
        """清空会话历史（软删除）."""
        with self._lock:
            try:
                self.connection.execute("BEGIN")

                # 软删除消息
                self.connection.execute(
                    """
                    UPDATE messages
                    SET is_deleted = 1
                    WHERE session_id = ?
                """,
                    (session_id,),
                )

                # 软删除会话
                self.connection.execute(
                    """
                    UPDATE sessions
                    SET is_deleted = 1
                    WHERE session_id = ?
                """,
                    (session_id,),
                )

                self.connection.execute("COMMIT")
                logger.info(f"Session cleared: {session_id}")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to clear session: {e}")
                raise

    async def delete_message(self, message_id: str) -> None:
        """删除单条消息（软删除）."""
        with self._lock:
            try:
                self.connection.execute("BEGIN")

                self.connection.execute(
                    """
                    UPDATE messages
                    SET is_deleted = 1
                    WHERE id = ?
                """,
                    (message_id,),
                )

                self.connection.execute("COMMIT")
                logger.debug(f"Message deleted: {message_id}")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to delete message: {e}")
                raise

    async def cleanup(self) -> None:
        """清理资源."""
        with self._lock:
            try:
                # 自动清理过期数据
                cutoff_date = datetime.utcnow() - timedelta(days=self.auto_cleanup_days)

                self.connection.execute("BEGIN")

                # 删除过期消息
                self.connection.execute(
                    """
                    DELETE FROM messages
                    WHERE is_deleted = 1 AND timestamp < ?
                """,
                    (cutoff_date,),
                )

                # 删除过期会话
                self.connection.execute(
                    """
                    DELETE FROM sessions
                    WHERE is_deleted = 1 AND updated_at < ?
                """,
                    (cutoff_date,),
                )

                self.connection.execute("COMMIT")

                # 关闭连接
                self.connection.close()
                logger.info("Database cleanup completed")

            except Exception as e:
                self.connection.execute("ROLLBACK")
                logger.error(f"Failed to cleanup database: {e}")
                raise
