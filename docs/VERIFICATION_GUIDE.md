# Memory V2 系统验证指南

本文档提供完整的验证步骤，确保 Memory V2 系统正确集成到 ChatAgent 中。

## 前置条件检查

### ✅ 已完成项目

- [x] Memory V2 核心功能实现
- [x] LLM 封装器（AgnoLLMWrapper）
- [x] DashScope Embeddings 集成
- [x] ChatAgent 完整集成
- [x] 数据库设置脚本
- [x] PostgreSQL + pgvector 配置
- [x] 配置文件更新
- [x] 环境变量示例

### 📋 验证清单

- [ ] PostgreSQL 16 运行中
- [ ] jarvis 数据库已创建
- [ ] pgvector 扩展已启用
- [ ] API keys 已配置
- [ ] 依赖已安装
- [ ] 应用启动成功
- [ ] Memory V2 初始化成功
- [ ] 对话和记忆功能正常

## 步骤 1: 环境配置

### 1.1 复制并编辑环境变量

```bash
# 复制示例配置
cp .env.example .env

# 编辑 .env 文件，填入真实的 API Keys
nano .env
```

### 1.2 必需的 API Keys

```bash
# DeepSeek（用于 LLM）
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

# 阿里云百炼（用于 Embedding）
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx
```

### 1.3 可选的 API Keys

```bash
# Exa 搜索（可选，用于网络搜索功能）
EXA_API_KEY=xxxxxxxxxxxxxxxx
```

### 1.4 验证配置

```bash
# 检查 .env 文件是否存在
ls -la .env

# 确认必需的配置项（不显示敏感信息）
grep -E "DEEPSEEK_API_KEY|DASHSCOPE_API_KEY" .env | wc -l
# 应该输出: 2
```

## 步骤 2: 数据库验证

### 2.1 验证 PostgreSQL 状态

```bash
# 检查 PostgreSQL 是否运行
pg_isready

# 应该输出类似:
# /tmp:5432 - accepting connections
```

### 2.2 重新运行数据库设置（如果需要）

```bash
python scripts/setup_database.py
```

预期输出：
```
============================================================
Jarvis Database Setup
============================================================

1. 连接到 PostgreSQL...
✅ 成功连接到 PostgreSQL

2. 检查 jarvis 数据库...
✅ jarvis 数据库已存在

3. 连接到 jarvis 数据库...
✅ 成功连接到 jarvis 数据库

4. 检查 pgvector 扩展...
✅ pgvector 扩展已启用

5. 验证 pgvector 功能...
✅ pgvector 功能正常 (测试向量: [1,2,3])

6. 检查 Memory V2 表...
📝 Memory V2 表将在应用启动时自动创建

============================================================
✅ 数据库设置完成！
============================================================
```

### 2.3 手动验证数据库（可选）

```bash
# 连接到数据库
psql -U niko -d jarvis

# 验证 pgvector 扩展
SELECT * FROM pg_extension WHERE extname = 'vector';

# 退出
\q
```

## 步骤 3: 依赖安装

### 3.1 同步项目依赖

```bash
# 使用 uv 同步所有依赖
uv sync
```

### 3.2 验证关键依赖

```bash
# 检查 asyncpg（PostgreSQL 驱动）
python -c "import asyncpg; print(f'asyncpg: {asyncpg.__version__}')"

# 检查 OpenAI（用于 DashScope）
python -c "import openai; print(f'openai: {openai.__version__}')"

# 检查 Agno
python -c "import agno; print('agno: installed')"
```

## 步骤 4: 启动应用

### 4.1 启动开发服务器

```bash
# 使用 uvicorn 启动（带热重载）
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4.2 检查启动日志

关键日志信息应包括：

```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4.3 Memory V2 初始化日志

在首次启动或 ChatAgent 初始化时，应该看到：

```
INFO:app.agents.chat_agent:Initializing ChatAgent with Agno 2.0, ExaTools, and Memory V2
INFO:app.core.embeddings:Initialized DashScope Embeddings: model=text-embedding-v4, base_url=https://dashscope.aliyuncs.com/compatible-mode/v1
INFO:app.agents.memory_v2.manager:Initializing MemoryManager with config: ...
INFO:app.agents.memory_v2.manager:Database tables created successfully
INFO:app.agents.chat_agent:Memory V2 initialized successfully
INFO:app.agents.chat_agent:ChatAgent initialized successfully with X tool(s)
```

### 4.4 如果 Memory V2 初始化失败

应该看到警告但应用继续运行（优雅降级）：

```
WARNING:app.agents.chat_agent:Failed to initialize Memory V2: [错误信息]
WARNING:app.agents.chat_agent:Continuing without Memory V2 (long-term knowledge disabled)
INFO:app.agents.chat_agent:ChatAgent initialized successfully with X tool(s)
```

## 步骤 5: API 测试

### 5.1 健康检查

```bash
# 测试基本连接
curl http://localhost:8000/

# 应该返回类似:
# {"message":"Jarvis API is running"}
```

### 5.2 测试聊天 API（基本对话）

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，我叫张三。",
    "session_id": "test-session-001"
  }'
```

预期响应：
```json
{
  "response": "你好，张三！很高兴认识你。有什么我可以帮助你的吗？",
  "session_id": "test-session-001",
  "model": "deepseek/deepseek-chat"
}
```

### 5.3 测试记忆功能

#### 第一轮对话（建立记忆）

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我喜欢编程，特别是 Python 和 FastAPI。",
    "session_id": "test-session-002"
  }'
```

检查后端日志，应该看到：
```
INFO:app.agents.chat_agent:Extracted X facts: ['用户喜欢编程', '用户喜欢 Python', '用户喜欢 FastAPI']
INFO:app.agents.chat_agent:Long-term memory operations: X
```

#### 第二轮对话（测试记忆召回）

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我应该学习什么新技术？",
    "session_id": "test-session-002"
  }'
```

AI 应该能够基于之前的记忆（你喜欢 Python 和 FastAPI）给出相关建议。

### 5.4 测试流式响应（可选）

```bash
curl -N -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请介绍一下你自己。",
    "session_id": "test-session-003"
  }'
```

应该看到逐字输出的响应流。

## 步骤 6: 数据库验证

### 6.1 检查表创建

```bash
psql -U niko -d jarvis -c "\dt"
```

应该看到以下表：
- `long_term_memories` - 长期记忆存储
- `memory_history` - 记忆历史记录

### 6.2 查看存储的记忆

```bash
# 查看长期记忆
psql -U niko -d jarvis -c "SELECT id, user_id, fact_text, confidence, category, created_at FROM long_term_memories LIMIT 5;"

# 查看记忆历史
psql -U niko -d jarvis -c "SELECT id, user_id, message_type, created_at FROM memory_history LIMIT 5;"
```

### 6.3 测试向量搜索（高级）

```bash
# 获取一个实际的向量并测试相似度搜索
psql -U niko -d jarvis -c "
SELECT
    fact_text,
    confidence,
    1 - (embedding <=> (SELECT embedding FROM long_term_memories LIMIT 1)) AS similarity
FROM long_term_memories
ORDER BY similarity DESC
LIMIT 5;
"
```

## 步骤 7: 端到端测试场景

### 场景 1: 多轮对话与记忆

```bash
# 第 1 轮: 建立个人信息
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我是一名软件工程师，在上海工作，主要使用 Python 开发。",
    "session_id": "e2e-test-001"
  }'

# 第 2 轮: 建立兴趣爱好
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我喜欢阅读技术书籍，特别是关于系统设计和分布式系统的。",
    "session_id": "e2e-test-001"
  }'

# 第 3 轮: 测试记忆召回
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "推荐一些适合我的学习资源。",
    "session_id": "e2e-test-001"
  }'
```

验证点：
- ✅ 第 3 轮回复应该提到 Python、系统设计、分布式系统
- ✅ 后端日志显示事实提取成功
- ✅ 数据库中有相应的记忆记录

### 场景 2: 跨会话记忆（使用相同 user_id）

注意：当前实现中 `user_id = session_id`，如果需要跨会话记忆，需要修改配置。

## 步骤 8: 性能验证

### 8.1 响应时间测试

```bash
# 使用 time 命令测量响应时间
time curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello",
    "session_id": "perf-test"
  }'
```

正常响应时间：
- 首次调用（包含初始化）: 2-5 秒
- 后续调用: 1-3 秒

### 8.2 并发测试（可选）

```bash
# 安装 apache bench（如果没有）
# macOS: brew install httpd
# Ubuntu: sudo apt-get install apache2-utils

# 运行并发测试（10 个并发，总共 100 个请求）
ab -n 100 -c 10 -p post_data.json -T application/json \
  http://localhost:8000/api/v1/chat
```

## 故障排除

### 问题 1: Memory V2 初始化失败

**错误**: `Failed to initialize Memory V2: database "jarvis" does not exist`

**解决**:
```bash
python scripts/setup_database.py
```

### 问题 2: pgvector 扩展未找到

**错误**: `extension "vector" is not available`

**解决**:
```bash
# 安装 pgvector
brew install pgvector  # macOS
# 或
sudo apt-get install postgresql-16-pgvector  # Ubuntu

# 重新运行设置脚本
python scripts/setup_database.py
```

### 问题 3: API Key 无效

**错误**: `AuthenticationError` 或 `APIError: Invalid API key`

**解决**:
1. 检查 `.env` 文件中的 API Key 是否正确
2. 确认 API Key 没有被引号包围
3. 验证 API Key 在提供商控制台中是否有效

### 问题 4: Embedding 维度不匹配

**错误**: `dimension mismatch: expected 1536, got XXXX`

**解决**:
1. 获取实际的 embedding 维度:
```python
from openai import AsyncOpenAI
import asyncio

async def get_dimension():
    client = AsyncOpenAI(
        api_key="your-dashscope-key",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    response = await client.embeddings.create(
        model="text-embedding-v4",
        input="test"
    )
    print(f"Actual dimension: {len(response.data[0].embedding)}")

asyncio.run(get_dimension())
```

2. 更新 `.env` 文件中的 `EMBEDDING_DIMENSIONS`

### 问题 5: 导入错误

**错误**: `ModuleNotFoundError: No module named 'xxx'`

**解决**:
```bash
# 重新同步依赖
uv sync

# 或手动安装缺失的包
uv add <package-name>
```

## 验证通过标准

✅ **所有以下条件都满足表示验证通过**:

1. **数据库**: PostgreSQL 运行，jarvis 数据库和 pgvector 扩展正常
2. **应用启动**: 应用成功启动，没有致命错误
3. **Memory V2 初始化**: 看到 "Memory V2 initialized successfully" 日志
4. **基本对话**: 聊天 API 正常响应
5. **事实提取**: 后端日志显示事实被成功提取
6. **数据持久化**: 数据库中有 long_term_memories 和 memory_history 记录
7. **记忆召回**: AI 能够在后续对话中使用之前的记忆

## 下一步

验证通过后，你可以：

1. **开发前端**: 创建用户界面与 API 交互
2. **添加功能**: 实现语音输入/输出、多模态支持
3. **优化性能**: 调整 pgvector 索引、缓存策略
4. **部署**: 准备生产环境配置

## 需要帮助？

如果遇到验证问题：

1. 检查日志文件: `logs/app.log`
2. 启用详细日志: 设置 `.env` 中 `LOG_LEVEL=DEBUG`
3. 查看数据库日志: `tail -f /usr/local/var/log/postgresql@16.log` (macOS)

---

**文档版本**: 1.0
**最后更新**: 2025-01-14
**适用版本**: Jarvis v0.1.0 + Memory V2
