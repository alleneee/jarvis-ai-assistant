# 记忆管理系统 V2 - 基于 mem0 的多维度记忆

> 借鉴 mem0 核心设计，实现短期/长期记忆分层管理 + LLM 内容抽取

## 核心特性

### 1. 多维度记忆分层
```
短期记忆 (Short-term Memory)
├── 用途：最近的对话上下文
├── 存储：内存 / Redis
├── 特点：快速访问，自动过期
└── 容量：保留最近 N 轮对话

长期记忆 (Long-term Memory)
├── 用途：重要事实、知识、偏好
├── 存储：PostgreSQL + pgvector
├── 特点：语义搜索，永久保存
└── 来源：从短期记忆中 LLM 提取

程序性记忆 (Procedural Memory)
├── 用途：任务步骤、工作流程
├── 存储：PostgreSQL
├── 特点：结构化存储
└── 触发：特定任务场景
```

### 2. LLM 内容抽取流程
```
用户输入 → 短期记忆存储 → LLM 分析
                              ↓
                    提取关键事实（facts）
                              ↓
                    ┌─────────┴─────────┐
                    ↓                   ↓
            搜索相似长期记忆      判断是否重要
                    ↓                   ↓
            ADD / UPDATE / DELETE   决定存储策略
                    ↓
            向量化 + 存储到 PostgreSQL
```

### 3. 存储架构

#### 短期记忆存储
```python
# 内存版本
class InMemoryShortTermStore:
    - 使用 deque 保存最近 N 条消息
    - 提供 add / get_recent / clear 接口

# Redis 版本（可选）
class RedisShortTermStore:
    - 使用 Redis List 存储消息
    - 设置 TTL 自动过期
    - 支持分布式部署
```

#### 长期记忆存储
```python
# PostgreSQL + pgvector
class PostgresLongTermStore:
    - 使用 pgvector 扩展进行向量存储
    - 表结构：
        * id: UUID
        * user_id / agent_id / session_id
        * memory_text: 记忆内容
        * embedding: vector(1536)  # OpenAI/DeepSeek embedding
        * metadata: JSONB（角色、时间戳等）
        * created_at / updated_at
    - 支持语义搜索（cosine similarity）
    - 支持元数据过滤
```

## 实现架构

```
app/agents/memory_v2/
├── __init__.py
├── config.py              # 记忆配置
├── models.py              # 数据模型
├── extractors/
│   ├── __init__.py
│   ├── base.py            # 抽取器基类
│   └── llm_extractor.py   # LLM 事实抽取器
├── stores/
│   ├── __init__.py
│   ├── short_term/
│   │   ├── memory.py      # 内存实现
│   │   └── redis.py       # Redis 实现（可选）
│   └── long_term/
│       └── postgres.py    # PostgreSQL + pgvector
└── manager.py             # 记忆管理器（统一接口）
```

## 核心 API 设计

### 记忆管理器
```python
class MemoryManager:
    """统一的记忆管理接口"""

    def __init__(
        self,
        config: MemoryV2Config,
        llm_client,  # LiteLLM 客户端
        embedding_model,  # Embedding 模型
    ):
        self.short_term = create_short_term_store(config)
        self.long_term = PostgresLongTermStore(config)
        self.extractor = LLMFactExtractor(llm_client)
        self.embedding_model = embedding_model

    async def add(
        self,
        messages: list[dict],
        user_id: str,
        extract_facts: bool = True,
    ) -> dict:
        """
        添加消息到记忆系统

        Args:
            messages: 对话消息列表
            user_id: 用户 ID
            extract_facts: 是否提取事实到长期记忆

        Returns:
            {
                "short_term": [...],  # 短期记忆
                "long_term": [...],   # 提取的长期记忆
            }
        """
        # 1. 存储到短期记忆
        await self.short_term.add_messages(user_id, messages)

        # 2. LLM 提取事实（如果启用）
        if extract_facts:
            facts = await self.extractor.extract_facts(messages)

            # 3. 处理每个事实
            results = []
            for fact in facts:
                # 搜索相似记忆
                similar = await self.long_term.search(
                    text=fact,
                    user_id=user_id,
                    limit=5
                )

                # 决定操作（ADD/UPDATE/DELETE）
                action = await self.extractor.decide_action(
                    new_fact=fact,
                    existing_memories=similar
                )

                # 执行操作
                if action["type"] == "ADD":
                    embedding = await self.embedding_model.embed(fact)
                    memory_id = await self.long_term.add(
                        user_id=user_id,
                        text=fact,
                        embedding=embedding
                    )
                    results.append({"id": memory_id, "text": fact, "event": "ADD"})

                elif action["type"] == "UPDATE":
                    # 更新现有记忆
                    ...

            return {
                "short_term": messages,
                "long_term": results
            }

    async def search(
        self,
        query: str,
        user_id: str,
        memory_type: str = "long_term",
        limit: int = 10,
    ) -> list[dict]:
        """搜索记忆"""
        if memory_type == "short_term":
            return await self.short_term.get_recent(user_id, limit)
        else:
            embedding = await self.embedding_model.embed(query)
            return await self.long_term.search(
                embedding=embedding,
                user_id=user_id,
                limit=limit
            )

    async def get_context(
        self,
        user_id: str,
        include_short: bool = True,
        include_long: bool = True,
        long_term_limit: int = 5,
    ) -> dict:
        """
        获取完整对话上下文

        Returns:
            {
                "short_term": [...],  # 最近对话
                "long_term": [...],   # 相关长期记忆
            }
        """
        context = {}

        if include_short:
            context["short_term"] = await self.short_term.get_recent(user_id)

        if include_long:
            # 基于最近对话检索相关长期记忆
            recent_text = " ".join([m["content"] for m in context["short_term"]])
            context["long_term"] = await self.search(
                query=recent_text,
                user_id=user_id,
                memory_type="long_term",
                limit=long_term_limit
            )

        return context
```

### LLM 事实抽取器
```python
class LLMFactExtractor:
    """使用 LLM 从对话中提取关键事实"""

    FACT_EXTRACTION_PROMPT = """
从以下对话中提取关键事实和信息。

对话内容：
{messages}

请提取：
1. 用户的偏好和兴趣
2. 重要的个人信息
3. 明确的需求和目标
4. 有价值的知识点

以 JSON 格式返回：
{
    "facts": [
        "事实1",
        "事实2"
    ]
}
"""

    async def extract_facts(self, messages: list[dict]) -> list[str]:
        """从对话中提取事实"""
        response = await self.llm.generate_response(
            messages=[{
                "role": "system",
                "content": self.FACT_EXTRACTION_PROMPT.format(
                    messages=self._format_messages(messages)
                )
            }],
            response_format={"type": "json_object"}
        )

        data = json.loads(response)
        return data.get("facts", [])

    async def decide_action(
        self,
        new_fact: str,
        existing_memories: list[dict]
    ) -> dict:
        """决定对新事实的操作（ADD/UPDATE/DELETE）"""
        if not existing_memories:
            return {"type": "ADD"}

        # 使用 LLM 判断是否需要更新或删除
        prompt = f"""
现有记忆：
{json.dumps(existing_memories, ensure_ascii=False, indent=2)}

新事实：
{new_fact}

判断应该执行什么操作：
- ADD: 如果是全新信息
- UPDATE: 如果需要更新现有记忆（指定 id 和新内容）
- DELETE: 如果新信息表明旧记忆已过时
- NONE: 如果信息已存在且无需改变

返回 JSON:
{{"type": "ADD|UPDATE|DELETE|NONE", "id": "...", "text": "..."}}
"""
        response = await self.llm.generate_response(
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        return json.loads(response)
```

## 配置类
```python
class MemoryV2Config(BaseModel):
    """记忆系统配置"""

    # 短期记忆配置
    short_term_type: str = Field(
        default="memory",
        description="短期记忆类型: memory, redis"
    )
    short_term_max_messages: int = Field(
        default=20,
        description="短期记忆保留的最大消息数"
    )

    # Redis 配置（如果使用）
    redis_url: Optional[str] = Field(
        default=None,
        description="Redis 连接 URL"
    )
    redis_ttl: int = Field(
        default=3600,
        description="Redis 消息 TTL（秒）"
    )

    # 长期记忆配置
    postgres_url: str = Field(
        default="postgresql://user:pass@localhost/jarvis",
        description="PostgreSQL 连接 URL"
    )
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="Embedding 模型名称"
    )
    embedding_dimensions: int = Field(
        default=1536,
        description="Embedding 向量维度"
    )

    # 事实抽取配置
    enable_fact_extraction: bool = Field(
        default=True,
        description="是否启用事实抽取"
    )
    extraction_threshold: float = Field(
        default=0.8,
        description="相似度阈值，超过则考虑更新"
    )
```

## 数据库 Schema（PostgreSQL）

```sql
-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 长期记忆表
CREATE TABLE long_term_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    agent_id TEXT,
    session_id TEXT,
    memory_text TEXT NOT NULL,
    embedding vector(1536) NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT FALSE
);

-- 索引
CREATE INDEX idx_memories_user_id ON long_term_memories(user_id);
CREATE INDEX idx_memories_embedding ON long_term_memories
    USING ivfflat (embedding vector_cosine_ops);

-- 历史记录表（追踪记忆变更）
CREATE TABLE memory_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    memory_id UUID REFERENCES long_term_memories(id),
    old_text TEXT,
    new_text TEXT,
    event TEXT, -- ADD, UPDATE, DELETE
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 使用示例

### 基础使用
```python
from app.agents.memory_v2 import MemoryManager, MemoryV2Config

# 初始化
config = MemoryV2Config(
    short_term_type="memory",
    postgres_url="postgresql://...",
)
memory = MemoryManager(config, llm_client, embedding_model)

# 添加对话
result = await memory.add(
    messages=[
        {"role": "user", "content": "我喜欢Python编程"},
        {"role": "assistant", "content": "很好！Python是一门优秀的语言"},
    ],
    user_id="user_123",
    extract_facts=True
)

# 结果:
# {
#     "short_term": [...],
#     "long_term": [
#         {"id": "...", "text": "用户喜欢Python编程", "event": "ADD"}
#     ]
# }

# 搜索记忆
memories = await memory.search(
    query="用户的编程偏好",
    user_id="user_123",
    memory_type="long_term"
)

# 获取完整上下文
context = await memory.get_context(user_id="user_123")
# {
#     "short_term": [最近20条对话],
#     "long_term": [相关的5条长期记忆]
# }
```

### 集成到 ChatAgent
```python
class ChatAgent:
    def __init__(self, settings: Settings):
        self.memory = MemoryManager(
            config=settings.memory_v2_config,
            llm_client=self.llm,
            embedding_model=self.embedding_model
        )

    async def execute(self, user_message: str, user_id: str):
        # 1. 获取上下文
        context = await self.memory.get_context(user_id)

        # 2. 构建提示（包含长期记忆）
        system_prompt = self._build_system_prompt(context["long_term"])

        # 3. 构建消息（包含短期记忆）
        messages = [
            {"role": "system", "content": system_prompt},
            *context["short_term"][-5:],  # 最近5轮对话
            {"role": "user", "content": user_message}
        ]

        # 4. 调用 LLM
        response = await self.agent.arun(messages)

        # 5. 更新记忆
        await self.memory.add(
            messages=[
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": response}
            ],
            user_id=user_id
        )

        return response
```

## 实现优先级

### Phase 1（核心功能）
- [x] 短期记忆：内存实现
- [ ] 长期记忆：PostgreSQL + pgvector
- [ ] LLM 事实抽取器
- [ ] 基础 MemoryManager

### Phase 2（增强功能）
- [ ] Redis 短期记忆实现
- [ ] 记忆更新和删除逻辑
- [ ] 程序性记忆支持

### Phase 3（优化）
- [ ] 异步批量处理
- [ ] 缓存优化
- [ ] 性能监控

## 技术栈

- **LLM**: DeepSeek / OpenAI (通过 LiteLLM)
- **Embedding**: DeepSeek / OpenAI text-embedding-3-small
- **向量数据库**: PostgreSQL + pgvector
- **缓存**: Redis（可选）
- **ORM**: SQLAlchemy / asyncpg
