# Memory V2 集成总结

## ✅ 完成的工作

### 1. Memory V2 系统实现 (/Users/niko/jarvis/app/agents/memory_v2/)

#### 核心组件
- **config.py**: 配置类（MemoryV2Config）
- **models.py**: 数据模型（Message, LongTermMemory, ExtractedFact, MemoryAction 等）
- **manager.py**: 统一管理接口（MemoryManager）
- **extractors/llm_extractor.py**: LLM 事实抽取器
- **stores/short_term/memory.py**: 内存短期存储（deque）
- **stores/long_term/postgres.py**: PostgreSQL + pgvector 长期存储
- **README.md**: 完整的使用文档

#### 功能特性
✅ 多维度记忆分层（短期/长期）
✅ LLM 智能事实抽取
✅ 记忆操作决策（ADD/UPDATE/DELETE/NONE）
✅ PostgreSQL + pgvector 语义搜索
✅ 余弦相似度检索
✅ 元数据过滤（user_id, agent_id, session_id）
✅ 软删除模式
✅ 变更历史追踪

### 2. 测试验证 (/Users/niko/jarvis/tests/test_memory_v2.py)

✅ 所有测试通过！

测试覆盖：
- MemoryV2Config 配置创建
- 短期记忆存储（添加、获取、自动淘汰、清空）
- LLM 事实抽取器（提取 2 个事实）
- Embedding 向量化（1536 维）
- MemoryManager 基础功能

### 3. 配置更新 (/Users/niko/jarvis/app/config.py)

```python
from app.agents.memory_v2.config import MemoryV2Config

class Settings(BaseSettings):
    # ...

    # Memory V2 配置（多维度记忆管理）
    memory_v2_config: MemoryV2Config = Field(
        default_factory=MemoryV2Config,
        description="Memory V2 配置（多维度记忆 + LLM 抽取）",
    )
```

### 4. Embedding 模型封装 (/Users/niko/jarvis/app/core/embeddings.py)

```python
class LiteLLMEmbeddings:
    """LiteLLM Embedding 模型封装."""

    async def embed(self, text: str) -> list[float]:
        """将文本转换为向量."""
        # 使用 litellm.aembedding()
```

### 5. LLM 客户端封装 (/Users/niko/jarvis/app/core/llm_wrapper.py)

```python
class AgnoLLMWrapper:
    """Agno LiteLLM 封装，提供 Memory V2 所需的接口."""

    async def generate_response(
        self,
        messages: list[dict[str, str]],
        response_format: dict[str, Any] | None = None,
    ) -> str:
        """生成响应（用于事实抽取）."""
```

### 6. ChatAgent 集成 (/Users/niko/jarvis/app/agents/chat_agent.py)

#### 修改内容

**__init__() 方法**:
```python
self.memory_v2: MemoryManager | None = None
self.user_id = self.session_id
```

**initialize() 方法**:
```python
# 创建 LLM 封装
llm_wrapper = AgnoLLMWrapper(self._model)

# 创建 Embedding 模型
embedding_model = LiteLLMEmbeddings(
    model=self.settings.memory_v2_config.embedding_model,
    api_key=self.settings.deepseek_api_key,
)

# 创建 MemoryManager
self.memory_v2 = MemoryManager(
    config=self.settings.memory_v2_config,
    llm_client=llm_wrapper,
    embedding_model=embedding_model,
)

# 初始化（创建数据库表）
await self.memory_v2.initialize()
```

**_update_history() 方法**:
```python
# 添加到 Memory V2（自动提取事实）
if self.memory_v2:
    result = await self.memory_v2.add(
        messages=[
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": assistant_response},
        ],
        user_id=self.user_id,
        extract_facts=True,
    )
```

**cleanup() 方法**:
```python
# 清理 Memory V2
if self.memory_v2:
    await self.memory_v2.cleanup()
```

### 7. 依赖更新 (/Users/niko/jarvis/pyproject.toml)

```toml
dependencies = [
    # ...
    "asyncpg>=0.29.0",  # ✅ 已添加
]
```

## 📋 当前状态

### 已完成 ✅
1. ✅ Memory V2 核心系统实现
2. ✅ 独立功能测试通过
3. ✅ Settings 配置更新
4. ✅ Embedding 模型封装
5. ✅ LLM 客户端封装
6. ✅ ChatAgent 完全集成

### 集成策略
采用**共存方式**：
- **简单记忆存储**：继续用于对话历史管理
- **Memory V2**：用于长期知识和事实抽取

### 错误处理
- Memory V2 初始化失败时，ChatAgent 会继续运行（降级为无长期记忆模式）
- 日志记录所有 Memory V2 操作和错误

## 📌 后续步骤

### 1. 数据库准备（必需）

#### 安装 PostgreSQL
```bash
# macOS
brew install postgresql@16

# 启动服务
brew services start postgresql@16
```

#### 安装 pgvector 扩展
```bash
# 下载并安装 pgvector
git clone https://github.com/pgvector/pgvector.git
cd pgvector
make
make install

# 或使用 Homebrew
brew install pgvector
```

#### 创建数据库
```bash
# 创建数据库
createdb jarvis

# 连接数据库
psql jarvis

# 启用 pgvector 扩展
CREATE EXTENSION vector;

# 验证
SELECT * FROM pg_extension WHERE extname = 'vector';
```

### 2. 配置环境变量（可选）

在 `.env` 文件中配置：

```bash
# PostgreSQL 连接
POSTGRES_URL=postgresql://localhost:5432/jarvis

# Embedding 模型（使用 DeepSeek 或 OpenAI）
EMBEDDING_MODEL=text-embedding-3-small
DEEPSEEK_API_KEY=your_api_key_here

# Memory V2 配置
SHORT_TERM_MAX_MESSAGES=20
ENABLE_FACT_EXTRACTION=true
EXTRACTION_THRESHOLD=0.85
```

### 3. 测试完整流程

```bash
# 运行应用
python -m uvicorn app.main:app --reload

# 或使用 uv
uv run uvicorn app.main:app --reload
```

### 4. 验证 Memory V2 功能

#### API 测试
```bash
# 发送对话（会自动提取事实）
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我喜欢 Python 编程，特别是 FastAPI"
  }'

# 查看日志
# 应该看到：
# - "Extracted N facts: ..."
# - "Long-term memory operations: N"
```

#### 日志监控
查看日志文件 `logs/app.log`，确认：
- ✅ "Memory V2 initialized successfully"
- ✅ "Extracted N facts: ..."
- ✅ "Long-term memory operations: N"

### 5. 性能优化（可选）

#### 数据库索引优化
```sql
-- 如果数据量大，优化向量索引
ALTER INDEX idx_long_term_memories_embedding
SET (lists = 100);  -- 根据数据量调整

-- 分析表统计信息
ANALYZE long_term_memories;
```

#### 批量 Embedding
修改 `LiteLLMEmbeddings` 使用 `embed_batch()` 方法：
```python
# 批量处理多个文本
embeddings = await embedding_model.embed_batch(texts)
```

### 6. 使用长期记忆上下文（高级）

当前实现中，长期记忆会被自动存储，但还未在对话中主动使用。

#### 选项 A：手动查询长期记忆
```python
# 在 execute() 中
if self.memory_v2:
    # 获取相关长期记忆
    long_term_memories = await self.memory_v2.search(
        query=user_message,
        user_id=self.user_id,
        memory_type="long_term",
        limit=3,
    )

    # 构建包含长期记忆的提示
    # （需要修改 Agno Agent 的调用方式）
```

#### 选项 B：使用 get_context()
```python
# 获取完整上下文
context = await self.memory_v2.get_context(
    user_id=self.user_id,
    current_query=user_message,
)

# context.short_term: 最近对话
# context.long_term: 相关长期记忆
```

## 📊 架构总结

```
ChatAgent
    ├── Simple Memory (对话历史)
    │   └── InMemoryStore / SQLiteStore
    │
    └── Memory V2 (长期知识)
        ├── Short-term (最近上下文)
        │   └── InMemoryShortTermStore (deque)
        │
        └── Long-term (重要事实)
            ├── LLMFactExtractor (事实抽取)
            ├── PostgresLongTermStore (向量存储)
            └── LiteLLMEmbeddings (向量化)
```

## 🎯 核心优势

1. **智能事实抽取**: LLM 自动识别重要信息
2. **语义搜索**: 基于向量相似度的智能检索
3. **自动去重**: LLM 决策避免重复记忆
4. **变更追踪**: 完整的历史记录
5. **渐进式集成**: 与现有系统共存，不影响基本功能
6. **优雅降级**: 数据库不可用时自动降级

## 🔍 troubleshooting

### 问题 1: Memory V2 初始化失败
```
ERROR: database "jarvis" does not exist
```
**解决**: 创建数据库 `createdb jarvis`

### 问题 2: pgvector 扩展不可用
```
ERROR: extension "vector" does not exist
```
**解决**: 安装 pgvector 扩展并在数据库中启用

### 问题 3: Embedding API 失败
```
WARNING: Failed to update Memory V2: ...
```
**解决**: 检查 API Key 配置和网络连接

### 问题 4: 事实抽取返回空
```
INFO: Extracted 0 facts from conversation
```
**原因**: 对话内容可能不包含可提取的事实（闲聊、问候等）
**正常行为**: LLM 会过滤无实质内容的对话

## 📖 参考文档

- Memory V2 API: `app/agents/memory_v2/README.md`
- 测试代码: `tests/test_memory_v2.py`
- mem0 架构: `MEM0_ARCHITECTURE_DESIGN_ANALYSIS.md`
- pgvector 文档: https://github.com/pgvector/pgvector
