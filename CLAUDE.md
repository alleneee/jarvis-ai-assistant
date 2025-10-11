# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Jarvis AI Assistant 是一个基于 FastAPI、LiteLLM 和 Agno 的现代化 AI 助手项目，使用 Python 3.12+，支持多模型 LLM、流式响应、智能记忆管理和 Web 搜索功能。

## 核心技术栈

- **Python**: 3.12+ (使用现代特性)
- **FastAPI**: 0.115+ (异步 Web 框架)
- **Agno**: 2.0+ (高性能 Agent 框架，~10,000x 快于 LangGraph)
- **LiteLLM**: 1.52+ (多模型适配层)
- **包管理**: uv (现代化 Python 包管理工具)
- **数据库**: PostgreSQL + pgvector (向量存储，用于 Memory V2)
- **代码质量**: Ruff (格式化和检查)、Mypy (类型检查)、Pytest (测试)

## 常用开发命令

### 环境设置
```bash
# 创建虚拟环境
uv venv
source .venv/bin/activate  # macOS/Linux

# 安装依赖
uv pip install -e .
uv pip install -e ".[dev]"  # 开发依赖
```

### 运行应用
```bash
# 开发模式（热重载）
uvicorn app.main:app --reload --port 8000

# 或使用 Python 直接运行
python -m app.main

# 使用 uv
uv run uvicorn app.main:app --reload
```

### 代码质量
```bash
# 格式化代码（自动修复）
uv run ruff format .

# 代码检查（自动修复）
uv run ruff check . --fix

# 仅检查不修复
uv run ruff check .

# 类型检查
uv run mypy app/
```

### 测试
```bash
# 运行所有测试
uv run pytest

# 带覆盖率报告
uv run pytest --cov=app --cov-report=html

# 运行单个测试文件
uv run pytest tests/test_api/test_chat.py -v

# 运行特定测试
uv run pytest tests/test_api/test_chat.py::test_chat_endpoint -v

# 简写方式（如果配置了 alias）
pytest
pytest --cov=app
```

### 数据库管理（Memory V2）
```bash
# 创建数据库
createdb jarvis

# 连接数据库
psql jarvis

# 启用 pgvector 扩展
psql jarvis -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 验证扩展
psql jarvis -c "SELECT * FROM pg_extension WHERE extname = 'vector';"
```

## 架构设计

### 项目结构
```
app/
├── main.py              # FastAPI 应用入口
├── config.py            # 统一配置管理（整合所有子系统配置）
├── api/
│   ├── deps.py          # 依赖注入
│   └── v1/
│       └── chat.py      # 聊天 API 路由
├── agents/
│   ├── base.py          # Agent 抽象基类
│   ├── chat_agent.py    # 聊天 Agent（基于 Agno）
│   ├── orchestrator.py  # Agent 编排器（未来扩展）
│   ├── memory/          # 简单记忆系统（对话历史）
│   └── memory_v2/       # 高级记忆系统（LLM 事实抽取 + 向量检索）
│       ├── models.py
│       ├── manager.py
│       ├── extractors/
│       └── stores/
├── voice/               # 语音模块（ASR + VAD + TTS）
│   ├── __init__.py      # 模块导出
│   ├── protocols.py     # 类型协议定义（结构化子类型）
│   ├── deps.py          # 依赖注入工厂
│   ├── manager.py       # 语音管理器
│   ├── exceptions.py    # 语音异常
│   ├── funasr.py        # FunASR 实现
│   ├── silero_vad.py    # Silero VAD 实现
│   ├── edge_tts.py      # Edge TTS 实现
│   └── kokoro_tts.py    # Kokoro TTS 实现
├── services/
│   └── llm_service.py   # LLM 服务层（保留用于直接调用）
├── schemas/
│   └── chat.py          # 数据模型（Pydantic）
└── core/
    ├── exceptions.py    # 自定义异常
    ├── middleware.py    # 中间件
    ├── embeddings.py    # Embedding 模型封装
    └── llm_wrapper.py   # LLM 客户端封装
```

### 核心架构概念

#### 1. Agent 系统（基于 Agno）
- **BaseAgent**: 抽象基类，定义 Agent 生命周期（initialize/execute/cleanup）
- **ChatAgent**: 继承 BaseAgent，使用 Agno 的 `agno.Agent` 作为底层引擎
- **性能特点**: Agent 创建时间 ~2μs，内存使用 ~3.75 KiB
- **生命周期管理**: 使用异步上下文管理器（`async with`）

#### 2. 双层记忆架构
项目使用两个独立的记忆系统，互不干扰：

**Simple Memory (对话历史)**:
- 位置: `app/agents/memory/`
- 用途: 管理短期对话历史
- 实现: InMemoryStore（列表）或 SQLiteStore
- 特点: 简单、快速、无需外部依赖

**Memory V2 (智能记忆系统)**:
- 位置: `app/agents/memory_v2/`
- 用途: 长期知识管理和事实抽取
- 核心组件:
  - `LLMFactExtractor`: 使用 LLM 自动从对话中提取事实
  - `PostgresLongTermStore`: PostgreSQL + pgvector 向量存储
  - `InMemoryShortTermStore`: 基于 deque 的短期记忆
  - **Embedding 模型**: 支持 API (LiteLLM/DashScope) 和本地 BGE 模型
- 功能特性:
  - 自动事实抽取（ADD/UPDATE/DELETE/NONE 决策）
  - 语义搜索（余弦相似度）
  - 软删除和变更历史追踪
  - 优雅降级（数据库不可用时自动禁用）
  - **灵活的 Embedding**: 可选择在线 API 或本地模型 (BGE)

#### 3. 多模型支持（LiteLLM）
- 通过 LiteLLM 统一接口适配多个 LLM 提供商
- 支持自动 fallback 机制
- 主要模型: DeepSeek (默认), OpenAI, Anthropic
- 配置: 在 `.env` 中设置 `DEFAULT_MODEL` 和 `FALLBACK_MODELS`

#### 4. Web 搜索集成（Exa）
- 通过 `agno.tools.exa.ExaTools` 集成
- 需要配置 `EXA_API_KEY` 环境变量
- Agent 自动决定何时使用搜索工具

#### 5. 流式响应
- 支持 Server-Sent Events (SSE) 流式输出
- 非流式和流式双模式
- 统一的错误处理和状态码映射

#### 6. 语音处理模块
项目包含完整的语音处理能力:

**架构特点**:
- **Protocol-based 设计**: 使用 `typing.Protocol` 实现结构化子类型,而非抽象基类
- **扁平化目录**: 简洁的 Pythonic 结构,避免过度工程化
- **依赖注入**: 通过工厂函数统一创建和配置组件
- **生命周期管理**: 使用异步上下文管理器自动初始化和清理

**核心组件**:
- **ASR (自动语音识别)**: FunASR 实现,支持多语言识别
- **VAD (语音活动检测)**: Silero VAD 实现,用于语音端点检测
- **TTS (文本转语音)**:
  - Edge TTS (云端,默认)
  - Kokoro TTS (本地)

**使用方式**:
```python
from app.voice import VoiceManager
from app.voice.deps import get_voice_manager

# 通过依赖注入获取
voice_manager = get_voice_manager()

# 使用上下文管理器
async with voice_manager:
    # ASR: 语音转文本
    text = await voice_manager.transcribe_audio(audio_data)

    # VAD: 检测语音
    has_speech = await voice_manager.detect_speech(audio_chunk)

    # TTS: 文本转语音
    audio = await voice_manager.synthesize_speech(text)
```

#### 7. 统一配置管理
所有子系统配置整合到单一文件 `app/config.py`:

**配置结构**:
```python
from app.config import get_settings

settings = get_settings()

# 访问各子系统配置
settings.memory_config      # 简单记忆配置
settings.memory_v2_config   # Memory V2 配置
settings.voice_config       # 语音模块配置
```

**环境变量支持**:
- 使用 Pydantic Settings 自动从环境变量加载
- 嵌套配置支持,使用双下划线分隔 (例: `VOICE__ASR_ENABLED`)
- 所有配置都有类型提示和默认值

**配置优势**:
- 单一配置源,易于维护
- 类型安全和自动验证
- 支持多环境配置 (.env, .env.local)
- 完整的中文注释

### SOLID 原则应用

**严格遵守代码质量标准**:
- ✅ 每个方法 ≤ 50 行
- ✅ 每个类 ≤ 1000 行
- ✅ 完整的类型提示
- ✅ 所有公共方法都有 docstring

**设计原则**:
1. **单一职责 (SRP)**: 每个类和模块只负责单一功能
   - `ChatAgent`: 仅负责对话管理
   - `LLMService`: 仅负责 LLM 调用
   - `MemoryManager`: 仅负责记忆管理

2. **开闭原则 (OCP)**: 通过抽象基类实现扩展
   - `BaseAgent`: 所有 Agent 继承的基类
   - 异常体系: 层次化设计便于扩展

3. **里氏替换 (LSP)**: 所有 Agent 继承自 BaseAgent 可互相替换

4. **接口隔离 (ISP)**: 模块只依赖需要的接口

5. **依赖倒置 (DIP)**: 通过依赖注入实现松耦合
   - `deps.py`: 统一的依赖注入管理
   - 依赖抽象（Settings、BaseAgent）而非具体实现

### 异常处理体系

层次化异常设计（`app/core/exceptions.py`）:
```python
JarvisBaseException
├── LLMServiceException
│   ├── LLMAPIException
│   ├── LLMTimeoutException
│   └── LLMRateLimitException
├── AgentException
│   ├── AgentExecutionException
│   ├── AgentTimeoutException
│   └── AgentValidationException
└── MCPServiceException
    ├── MCPConnectionException
    └── MCPToolException
```

中间件统一处理异常，返回适当的 HTTP 状态码。

## 开发规范

### 代码风格
- **行长度**: 100 字符（Ruff 配置）
- **缩进**: 4 个空格
- **引号**: 双引号 `"`
- **导入排序**: 标准库 → 第三方库 → 本地应用（自动排序）
- **类型注解**: 所有公共 API 必须有完整类型提示
- **Docstring**: 使用 Google 风格

### 提交前检查清单
```bash
# 1. 格式化代码
uv run ruff format .

# 2. 代码检查
uv run ruff check . --fix

# 3. 类型检查（可选但推荐）
uv run mypy app/

# 4. 运行测试
uv run pytest

# 5. 检查覆盖率
uv run pytest --cov=app --cov-report=term-missing
```

### 异步编程规范
- 优先使用 `async/await` 而非同步代码
- Agent 方法必须是异步的（`async def`）
- 使用 `asyncio.create_task()` 进行后台任务
- 使用异步上下文管理器管理资源生命周期

### 配置管理
- **统一配置文件**: 所有子系统配置整合到 `app/config.py`
- **嵌套配置模型**: MemoryConfig, MemoryV2Config, VoiceConfig
- **环境变量支持**: 使用 Pydantic Settings 自动加载
- **类型安全**: 完整的类型提示和自动验证
- **中文注释**: 所有配置项都有详细的中文说明
- **默认值**: 合理的默认配置,开箱即用
- **配置隔离**: `.env` 文件存储环境变量（不提交到 Git）

## 常见开发场景

### 添加新的 Agent
1. 在 `app/agents/` 创建新文件
2. 继承 `BaseAgent` 抽象基类
3. 实现 `initialize()`, `execute()`, `cleanup()` 方法
4. 在 `deps.py` 添加依赖注入
5. 在路由中使用新 Agent

### 扩展现有 Agent 功能
推荐做法：将新功能作为现有 Agent 的技能扩展，而不是创建新 Agent
示例：语音功能集成到 ChatAgent
```python
class ChatAgent(BaseAgent):
    async def initialize(self):
        # 初始化语音功能（可选）
        self.voice_manager = get_voice_manager()
        await self.voice_manager.initialize()

    async def voice_chat(self, audio_data: bytes) -> dict:
        # 语音对话：ASR → LLM → TTS
        pass
```

### 添加新的 API 端点
1. 在 `app/api/v1/` 创建路由文件
2. 定义 Pydantic 模型（在 `app/schemas/`）
3. 使用依赖注入获取服务或 Agent
4. 在 `main.py` 注册路由

### 添加新的 LLM 模型
1. 在 `.env` 添加对应的 API Key
2. 更新 `DEFAULT_MODEL` 或 `FALLBACK_MODELS`
3. LiteLLM 自动处理模型路由

### 使用 Memory V2

#### 配置 Embedding 模型

Memory V2 支持两种 embedding 模式:

**本地模式 (推荐,免费无限制)**:
```bash
# .env 配置
MEMORY_V2_CONFIG__EMBEDDING_TYPE=local
MEMORY_V2_CONFIG__BGE_MODEL_PATH=models/bge
MEMORY_V2_CONFIG__BGE_DEVICE=cpu  # 或 cuda:0
MEMORY_V2_CONFIG__EMBEDDING_DIMENSIONS=768
```

**API 模式 (需要 API Key)**:
```bash
# .env 配置
MEMORY_V2_CONFIG__EMBEDDING_TYPE=api
MEMORY_V2_CONFIG__EMBEDDING_MODEL=text-embedding-3-small
MEMORY_V2_CONFIG__EMBEDDING_DIMENSIONS=1536
DASHSCOPE_API_KEY=your-key  # 或使用 OpenAI
```

详细配置见: `docs/LOCAL_BGE_EMBEDDING.md`

#### 使用示例

```python
# 在 ChatAgent 中已集成，自动使用
# 查看日志确认事实抽取:
# "Extracted N facts: ..."
# "Long-term memory operations: N"

# 手动使用:
from app.agents.memory_v2 import MemoryManager

memory = MemoryManager(config, llm_client, embedding_model)
await memory.initialize()

# 添加对话并提取事实
result = await memory.add(
    messages=[
        {"role": "user", "content": "我喜欢 Python"},
        {"role": "assistant", "content": "很好！"}
    ],
    user_id="user_123",
    extract_facts=True
)

# 搜索相关记忆
memories = await memory.search(
    query="用户的编程偏好",
    user_id="user_123",
    limit=5
)
```

### 使用语音模块

**基本使用**:
```python
from app.voice.deps import get_voice_manager

# 获取语音管理器
voice_manager = get_voice_manager()

# 使用上下文管理器自动初始化和清理
async with voice_manager:
    # 语音转文本 (ASR)
    text = await voice_manager.transcribe_audio(audio_data)
    print(f"识别结果: {text}")

    # 检测语音活动 (VAD)
    has_speech = await voice_manager.detect_speech(audio_chunk)
    if has_speech:
        print("检测到语音")

    # 文本转语音 (TTS)
    audio_bytes = await voice_manager.synthesize_speech("你好,世界!")

    # 流式 TTS
    async for audio_chunk in voice_manager.synthesize_speech_stream("长文本内容"):
        # 处理音频块
        pass
```

**完整语音对话流程**:
```python
# VAD + ASR + LLM + TTS 完整流程
async with voice_manager:
    # 1. 处理语音输入 (包含 VAD 过滤)
    user_text = await voice_manager.process_voice_input(
        audio_data=user_audio,
        language="zh",
        use_vad=True
    )

    if user_text:
        # 2. LLM 处理 (通过 ChatAgent)
        response_text = await chat_agent.chat(user_text)

        # 3. 生成语音响应
        response_audio = await voice_manager.generate_voice_response(
            text=response_text,
            voice="zh-CN-XiaoxiaoNeural",
            stream=False
        )
```

**配置语音组件**:
```python
# 在 .env 文件中配置
VOICE__ASR_ENABLED=true
VOICE__ASR_DEVICE=cpu
VOICE__VAD_ENABLED=true
VOICE__TTS_ENABLED=true
VOICE__TTS_ENGINE=edge  # edge 或 kokoro

# 访问配置
from app.config import get_settings
settings = get_settings()
print(f"ASR 启用: {settings.voice_config.asr_enabled}")
print(f"TTS 引擎: {settings.voice_config.tts_engine}")
```

## 重要注意事项

### 必需的环境变量
```bash
# 必需
DEEPSEEK_API_KEY=your-deepseek-api-key

# 可选（启用 Web 搜索）
EXA_API_KEY=your-exa-api-key

# 可选（启用 Memory V2）
POSTGRES_URL=postgresql://localhost:5432/jarvis
```

### Memory V2 数据库设置
如果要使用 Memory V2 智能记忆系统，必须:
1. 安装 PostgreSQL 16+
2. 安装 pgvector 扩展
3. 创建数据库并启用扩展
4. 配置 `POSTGRES_URL` 环境变量

如果数据库不可用，Memory V2 会自动禁用，不影响基本功能。

### 性能考虑
- Agno Agent 创建非常快（~2μs），无需担心性能
- 流式响应优先用于长文本生成
- Memory V2 的事实抽取是异步的，不阻塞响应
- 向量搜索在大规模数据时需要优化索引

### 测试策略
- 使用 pytest-asyncio 进行异步测试
- Mock 外部 API 调用（LLM、Embedding）
- 测试覆盖率目标: ≥ 80%
- AAA 模式: Arrange-Act-Assert

## 故障排查

### Memory V2 初始化失败
```
ERROR: database "jarvis" does not exist
```
解决: `createdb jarvis`

### pgvector 扩展不可用
```
ERROR: extension "vector" does not exist
```
解决: 安装 pgvector 并在数据库中启用

### LLM API 调用失败
检查:
1. API Key 是否正确配置
2. 网络连接是否正常
3. 是否有足够的 API 配额

### 事实抽取返回空
```
INFO: Extracted 0 facts from conversation
```
这是正常行为，对话内容可能不包含可提取的事实（闲聊、问候等）。

## 参考文档

- **API 文档**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc
- **健康检查**: http://localhost:8000/health
- **Memory V2**: `app/agents/memory_v2/README.md`
- **本地 Embedding**: `docs/LOCAL_BGE_EMBEDDING.md` ⭐ 新增
- **Embedding 实现**: `docs/EMBEDDING_IMPLEMENTATION_SUMMARY.md` ⭐ 新增
- **代码质量标准**: `docs/code-quality-standards.md`
- **项目总结**: `docs/PROJECT_SUMMARY.md`
- **Memory V2 集成**: `docs/MEMORY_V2_INTEGRATION_SUMMARY.md`
