## 多维度记忆管理系统

基于 mem0 核心设计的简化实现，支持短期/长期记忆分层 + LLM 自动事实抽取。

## 核心特性

✅ **多维度记忆分层**
- 短期记忆：最近对话（内存/Redis）
- 长期记忆：重要事实（PostgreSQL + pgvector）

✅ **LLM 智能抽取**
- 自动从对话中提取关键事实
- 自动决定记忆操作（ADD/UPDATE/DELETE）
- 自动合并重复记忆

✅ **语义搜索**
- 基于 pgvector 的向量检索
- 余弦相似度搜索
- 元数据过滤

## 快速开始

### 1. 安装依赖

```bash
# 安装 PostgreSQL 依赖
pip install asyncpg

# 确保 PostgreSQL 已安装 pgvector 扩展
# https://github.com/pgvector/pgvector
```

### 2. 配置

```python
from app.agents.memory_v2 import MemoryV2Config

config = MemoryV2Config(
    # 短期记忆配置
    short_term_type="memory",  # 或 "redis"
    short_term_max_messages=20,

    # 长期记忆配置
    postgres_url="postgresql://user:password@localhost:5432/jarvis",

    # Embedding 配置
    embedding_model="text-embedding-3-small",
    embedding_dimensions=1536,

    # 事实抽取配置
    enable_fact_extraction=True,
    extraction_threshold=0.85,
)
```

### 3. 初始化

```python
from app.agents.memory_v2 import MemoryManager

# 创建管理器
memory = MemoryManager(
    config=config,
    llm_client=your_llm_client,  # LiteLLM 客户端
    embedding_model=your_embedding_model,  # Embedding 模型
)

# 初始化（创建数据库表）
await memory.initialize()
```

### 4. 基础使用

#### 添加对话

```python
# 添加对话到记忆系统
result = await memory.add(
    messages=[
        {"role": "user", "content": "我喜欢 Python 编程"},
        {"role": "assistant", "content": "很好！Python 是一门优秀的语言"},
        {"role": "user", "content": "我特别喜欢用 FastAPI 构建 API"},
    ],
    user_id="user_123",
    extract_facts=True,  # 自动提取事实到长期记忆
)

# 结果示例：
# {
#     "short_term_added": 3,
#     "facts_extracted": [
#         "用户喜欢 Python 编程",
#         "用户特别喜欢用 FastAPI 构建 API"
#     ],
#     "long_term_results": [
#         {
#             "id": "uuid-1",
#             "text": "用户喜欢 Python 编程",
#             "event": "ADD",
#             "reason": "New information"
#         },
#         {
#             "id": "uuid-2",
#             "text": "用户特别喜欢用 FastAPI 构建 API",
#             "event": "ADD",
#             "reason": "New preference"
#         }
#     ]
# }
```

#### 搜索记忆

```python
# 搜索长期记忆
memories = await memory.search(
    query="用户的编程偏好",
    user_id="user_123",
    memory_type="long_term",
    limit=5,
    threshold=0.7,
)

for mem in memories:
    print(f"[{mem.score:.2f}] {mem.memory_text}")

# 输出示例：
# [0.95] 用户喜欢 Python 编程
# [0.92] 用户特别喜欢用 FastAPI 构建 API
```

#### 获取完整上下文

```python
# 获取完整的记忆上下文（用于 Agent）
context = await memory.get_context(
    user_id="user_123",
    current_query="帮我写一个 FastAPI 示例",
    include_short=True,
    include_long=True,
)

# context.short_term: 最近的对话
# context.long_term: 相关的长期记忆
```

## 集成到 ChatAgent

### 方案 1：完全替换现有记忆管理

```python
from app.agents.memory_v2 import MemoryManager, MemoryV2Config

class ChatAgent(BaseAgent):
    def __init__(self, settings: Settings):
        super().__init__(settings)

        # 初始化记忆管理器
        self.memory = MemoryManager(
            config=settings.memory_v2_config,
            llm_client=self.llm,
            embedding_model=self.embedding_model,
        )

        # 用户 ID（从设置或会话中获取）
        self.user_id = settings.user_id or "default_user"

    async def initialize(self) -> None:
        await super().initialize()
        await self.memory.initialize()

    async def execute(self, user_message: str, **kwargs):
        # 1. 获取记忆上下文
        context = await self.memory.get_context(
            user_id=self.user_id,
            current_query=user_message,
        )

        # 2. 构建系统提示（包含长期记忆）
        system_prompt = self._build_system_prompt(context.long_term)

        # 3. 构建完整对话（包含短期记忆）
        messages = [
            {"role": "system", "content": system_prompt},
            *[{"role": m.role, "content": m.content}
              for m in context.short_term[-5:]],  # 最近 5 轮
            {"role": "user", "content": user_message},
        ]

        # 4. 调用 LLM
        response = await self._agent.arun(messages)

        # 5. 更新记忆
        await self.memory.add(
            messages=[
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": response.content},
            ],
            user_id=self.user_id,
            extract_facts=True,
        )

        return response.content

    def _build_system_prompt(self, long_term_memories: list) -> str:
        """构建包含长期记忆的系统提示"""
        base_prompt = "你是一个智能助手。"

        if long_term_memories:
            memory_text = "\n".join([
                f"- {mem.memory_text}" for mem in long_term_memories
            ])
            base_prompt += f"\n\n关于用户的已知信息：\n{memory_text}"

        return base_prompt

    async def cleanup(self) -> None:
        await self.memory.cleanup()
        await super().cleanup()
```

### 方案 2：与现有记忆系统共存

保留现有的简单记忆系统用于对话历史，使用 V2 系统进行长期知识管理：

```python
class ChatAgent(BaseAgent):
    def __init__(self, settings: Settings):
        super().__init__(settings)

        # 保留原有的对话历史（简单列表）
        self.conversation_history = []

        # 添加 V2 记忆系统（用于长期知识）
        self.knowledge_memory = MemoryManager(
            config=settings.memory_v2_config,
            llm_client=self.llm,
            embedding_model=self.embedding_model,
        )

    async def execute(self, user_message: str, **kwargs):
        # 1. 获取长期知识
        knowledge = await self.knowledge_memory.search(
            query=user_message,
            user_id=self.user_id,
            memory_type="long_term",
            limit=3,
        )

        # 2. 使用对话历史 + 长期知识
        messages = [
            {"role": "system", "content": self._build_prompt(knowledge)},
            *self.conversation_history[-10:],
            {"role": "user", "content": user_message},
        ]

        # 3. 调用 LLM
        response = await self._agent.arun(messages)

        # 4. 更新对话历史
        self.conversation_history.extend([
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": response.content},
        ])

        # 5. 异步更新长期知识（不阻塞响应）
        asyncio.create_task(
            self.knowledge_memory.add(
                messages=[
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": response.content},
                ],
                user_id=self.user_id,
            )
        )

        return response.content
```

## 配置到 Settings

```python
# app/config.py

from app.agents.memory_v2.config import MemoryV2Config

class Settings(BaseSettings):
    # ... 现有配置 ...

    # V2 记忆管理配置
    memory_v2_config: MemoryV2Config = Field(
        default_factory=lambda: MemoryV2Config(
            short_term_type="memory",
            postgres_url=os.getenv(
                "POSTGRES_URL",
                "postgresql://localhost:5432/jarvis"
            ),
            enable_fact_extraction=True,
        ),
        description="V2 记忆管理配置",
    )
```

## API 参考

### MemoryManager

#### `add(messages, user_id, agent_id=None, session_id=None, extract_facts=True)`
添加消息到记忆系统

**参数：**
- `messages`: 对话消息列表
- `user_id`: 用户 ID
- `agent_id`: Agent ID（可选）
- `session_id`: 会话 ID（可选）
- `extract_facts`: 是否提取事实到长期记忆

**返回：** `MemoryAddResult`

#### `search(query, user_id, memory_type="long_term", limit=10, threshold=0.7)`
搜索记忆

**参数：**
- `query`: 查询文本
- `user_id`: 用户 ID
- `memory_type`: `"short_term"` 或 `"long_term"`
- `limit`: 返回数量
- `threshold`: 相似度阈值（0-1）

**返回：** 记忆列表

#### `get_context(user_id, current_query=None, ...)`
获取完整上下文

**返回：** `MemoryContext` (包含 `short_term` 和 `long_term`)

#### `get_all_long_term(user_id, limit=100)`
获取所有长期记忆

#### `delete_long_term(memory_id, soft=True)`
删除长期记忆

#### `clear_short_term(user_id)`
清空短期记忆

## 数据库 Schema

自动创建（运行 `initialize()` 时）：

```sql
-- 长期记忆表
CREATE TABLE long_term_memories (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    agent_id TEXT,
    session_id TEXT,
    memory_text TEXT NOT NULL,
    embedding vector(1536),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT FALSE
);

-- 历史记录表
CREATE TABLE memory_history (
    id UUID PRIMARY KEY,
    memory_id UUID REFERENCES long_term_memories(id),
    old_text TEXT,
    new_text TEXT,
    event TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_memories_user_id ON long_term_memories(user_id);
CREATE INDEX idx_memories_embedding ON long_term_memories
    USING ivfflat (embedding vector_cosine_ops);
```

## 注意事项

1. **PostgreSQL 依赖**：需要 PostgreSQL 数据库并安装 pgvector 扩展
2. **Embedding 模型**：需要提供实现 `embed(text)` 方法的 embedding 模型
3. **LLM 客户端**：需要实现 `generate_response()` 方法
4. **性能考虑**：向量搜索在大规模数据时可能较慢，建议建立合适的索引

## 下一步

- [ ] 添加 Redis 短期记忆支持
- [ ] 优化向量检索性能
- [ ] 添加程序性记忆支持
- [ ] 添加记忆导出/导入功能
- [ ] 添加记忆分析和可视化
