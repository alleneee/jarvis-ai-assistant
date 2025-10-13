# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Jarvis AI Assistant 是一个全栈 AI 助手项目，包含后端 API 服务和前端 Web 界面，支持多模型 LLM、流式响应、智能记忆管理、Web 搜索和完整的语音交互功能。

## 核心技术栈

### 后端技术栈
- **Python**: 3.12+ (使用现代特性)
- **FastAPI**: 0.115+ (异步 Web 框架)
- **Agno**: 2.0+ (高性能 Agent 框架，~10,000x 快于 LangGraph)
- **LiteLLM**: 1.52+ (多模型适配层)
- **包管理**: uv (现代化 Python 包管理工具)
- **数据库**: PostgreSQL + pgvector (向量存储，用于 Memory V2)
- **代码质量**: Ruff (格式化和检查)、Mypy (类型检查)、Pytest (测试)

### 前端技术栈
- **React**: 18.3+ (现代化前端框架)
- **TypeScript**: 5.4+ (类型安全)
- **Vite**: 5.1+ (快速构建工具)
- **shadcn/ui**: 组件库 (基于 Radix UI + Tailwind CSS)
- **Zustand**: 状态管理
- **Axios**: HTTP 客户端
- **React Markdown**: Markdown 渲染
- **包管理**: npm/pnpm

## 常用开发命令

### 后端环境设置
```bash
# 创建虚拟环境
uv venv
source .venv/bin/activate  # macOS/Linux

# 安装依赖
uv pip install -e .
uv pip install -e ".[dev]"  # 开发依赖
```

### 前端环境设置
```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install
# 或使用 pnpm
pnpm install
```

### 运行应用

**后端开发服务器**:
```bash
# 开发模式（热重载）
uvicorn app.main:app --reload --port 8000

# 或使用 Python 直接运行
python -m app.main

# 使用 uv
uv run uvicorn app.main:app --reload
```

**前端开发服务器**:
```bash
# 进入前端目录
cd frontend

# 启动开发服务器（热重载）
npm run dev
# 或使用 pnpm
pnpm dev

# 默认地址: http://localhost:5173
```

**全栈开发（同时运行前后端）**:
```bash
# 终端 1 - 后端
uvicorn app.main:app --reload --port 8000

# 终端 2 - 前端
cd frontend && npm run dev
```

### 前端构建和部署
```bash
cd frontend

# 构建生产版本
npm run build
# 或
pnpm build

# 预览生产构建
npm run preview
# 或
pnpm preview

# 代码检查
npm run lint
# 或
pnpm lint
```

### 后端代码质量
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

**后端结构**:
```
app/
├── main.py              # FastAPI 应用入口
├── config.py            # 统一配置管理（整合所有子系统配置）
├── api/
│   ├── deps.py          # 依赖注入
│   └── v1/
│       ├── chat.py      # 聊天 API 路由
│       └── voice.py     # 语音 API 路由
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

**前端结构**:
```
frontend/
├── src/
│   ├── main.tsx              # React 应用入口
│   ├── App.tsx               # 根组件
│   ├── types/
│   │   └── index.ts          # 类型定义（含语音类型）
│   ├── lib/
│   │   ├── api.ts            # API 客户端（含语音 API）
│   │   └── utils.ts          # 工具函数
│   ├── stores/
│   │   └── chatStore.ts      # Zustand 聊天状态管理
│   ├── components/
│   │   ├── ui/               # shadcn/ui 基础组件
│   │   │   ├── Button.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── ScrollArea.tsx
│   │   │   └── Toast.tsx
│   │   └── voice/            # 语音交互组件
│   │       ├── VoiceRecorder.tsx  # 语音录制 + ASR
│   │       ├── TTSPlayer.tsx      # TTS 播放器
│   │       └── index.ts           # 导出
│   ├── features/
│   │   └── chat/             # 聊天功能模块
│   │       ├── ChatContainer.tsx  # 聊天容器
│   │       ├── ChatInput.tsx      # 输入框（集成语音）
│   │       ├── MessageList.tsx    # 消息列表
│   │       └── MessageItem.tsx    # 消息项（集成 TTS）
│   └── styles/
│       └── globals.css       # 全局样式
├── public/                   # 静态资源
├── index.html                # HTML 入口
├── vite.config.ts            # Vite 配置
├── tailwind.config.js        # Tailwind CSS 配置
├── tsconfig.json             # TypeScript 配置
├── package.json              # 依赖管理
├── VOICE_FEATURE_GUIDE.md    # 语音功能使用指南
└── VOICE_IMPLEMENTATION_SUMMARY.md  # 语音实现总结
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

#### 8. 前端架构设计

**React 组件架构**:
- **组件化设计**: 功能独立、可复用的组件
- **类型安全**: 完整的 TypeScript 类型定义
- **状态管理**: Zustand 轻量级状态库
- **UI 组件**: shadcn/ui (Radix UI + Tailwind CSS)

**前端核心功能**:

**1. 聊天界面 (features/chat/)**:
```typescript
// 聊天容器 - 主要布局和逻辑
ChatContainer
├── MessageList      // 消息列表（滚动、渲染）
│   └── MessageItem  // 单条消息（Markdown + TTS）
└── ChatInput        // 输入框（文本 + 语音录制）
    └── VoiceRecorder  // 语音录制组件
```

**2. 语音交互组件 (components/voice/)**:

**VoiceRecorder 组件**:
- **功能**: 录音 → ASR 识别 → 自动发送消息
- **技术**: MediaRecorder API + audio enhancements
- **状态管理**: idle → recording → processing → idle
- **特性**:
  - 音频增强（回声消除、噪声抑制、自动增益）
  - 实时状态反馈
  - 支持取消录音
  - Toast 通知

```typescript
<VoiceRecorder
  onTranscribed={(text) => sendMessage(text)}
  language="zh"
/>
```

**TTSPlayer 组件**:
- **功能**: 文本 → TTS 合成 → 音频播放
- **技术**: Web Audio API + Blob URL
- **音频缓存**: LRU 策略（最多 50 条）
- **状态管理**: idle → loading → playing → idle
- **资源管理**: 自动清理 Blob URL，防止内存泄漏

```typescript
<TTSPlayer
  text={message.content}
  voice="zh-CN-XiaoxiaoNeural"
/>
```

**3. API 集成层 (lib/api.ts)**:
```typescript
// 统一的 API 客户端
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  timeout: 30000,
})

// 语音 API
export const voiceApi = {
  // ASR: 语音转文本
  transcribe: async (request: TranscribeRequest): Promise<TranscribeResponse>

  // TTS: 文本转语音
  synthesize: async (request: SynthesizeRequest): Promise<Blob>

  // TTS 流式（预留）
  synthesizeStream: (request: SynthesizeRequest): EventSource
}

// 聊天 API
export const chatApi = {
  sendMessage: async (message: string): Promise<ChatResponse>
  streamMessage: (message: string): EventSource
}
```

**4. 状态管理 (stores/chatStore.ts)**:
```typescript
// Zustand 状态存储
interface ChatStore {
  messages: Message[]           // 消息列表
  isLoading: boolean           // 加载状态
  sendMessage: (content: string) => Promise<void>
  sendMessageStream: (content: string) => Promise<void>
  clearMessages: () => void
}

// 流式响应处理
const sendMessageStream = async (content: string) => {
  const eventSource = chatApi.streamMessage(content)

  eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data)
    // 更新 AI 消息内容
    updateLastMessage(data.content)
  }
}
```

**前端开发规范**:
- **代码风格**: ESLint + Prettier 自动格式化
- **组件命名**: PascalCase (组件) + camelCase (函数/变量)
- **文件组织**: Feature-based 结构（按功能模块组织）
- **类型定义**: 所有组件和函数都有完整类型注解
- **CSS**: Tailwind CSS utility classes
- **错误处理**: try-catch + Toast 用户提示

#### 9. 全栈语音交互流程

完整的语音对话流程（前端 + 后端集成）:

```
用户点击麦克风
    ↓
[前端] VoiceRecorder 开始录音
    ↓
用户说话 → 停止录音
    ↓
[前端] 调用 /api/v1/voice/transcribe (FormData)
    ↓
[后端] FunASR 语音识别
    ↓
[后端] 返回识别文本 { text, language, confidence }
    ↓
[前端] 自动发送文本到聊天
    ↓
[后端] ChatAgent 处理 (LLM 生成回复)
    ↓
[前端] 显示 AI 消息 + TTS 播放按钮
    ↓
用户点击播放按钮
    ↓
[前端] TTSPlayer 调用 /api/v1/voice/synthesize
    ↓
[后端] Edge TTS / Kokoro TTS 生成音频
    ↓
[后端] 返回音频 Blob
    ↓
[前端] Web Audio API 播放音频
```

**性能优化**:
- **前端**: 音频缓存（LRU 50 条）、懒加载、资源自动清理
- **后端**: 异步处理、流式响应、优雅降级
- **网络**: 压缩传输、超时控制、错误重试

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

### Claude AI 开发指令

**后端开发**: Claude Code 在处理 Python 后端代码时，**必须使用 `python-pro` agent**。

该 agent 专为 Python 3.12+ 和本项目技术栈（FastAPI、Agno、LiteLLM）优化，能自动确保代码符合项目标准。

**前端开发**: Claude Code 在处理 React 前端代码时，**建议使用 `frontend-developer` agent**。

该 agent 专为 React + TypeScript 优化，熟悉现代前端开发实践和组件化设计。

### 后端代码风格
- **行长度**: 100 字符（Ruff 配置）
- **缩进**: 4 个空格
- **引号**: 双引号 `"`
- **导入排序**: 标准库 → 第三方库 → 本地应用（自动排序）
- **类型注解**: 所有公共 API 必须有完整类型提示
- **Docstring**: 使用 Google 风格

### 前端代码风格
- **行长度**: 100 字符（Prettier 配置）
- **缩进**: 2 个空格
- **引号**: 双引号 `"` (JSX 中使用双引号)
- **组件命名**: PascalCase (例: `ChatInput`, `VoiceRecorder`)
- **函数/变量命名**: camelCase (例: `handleSubmit`, `isLoading`)
- **类型定义**: 所有 Props 和函数都有完整 TypeScript 类型
- **CSS**: 优先使用 Tailwind utility classes
- **导入排序**: React → 第三方库 → 项目组件 → 工具函数 → 类型 → 样式

### 后端提交前检查清单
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

### 前端提交前检查清单
```bash
cd frontend

# 1. 代码检查和自动修复
npm run lint
# 或
pnpm lint

# 2. 类型检查
npx tsc --noEmit

# 3. 构建测试（确保构建成功）
npm run build
# 或
pnpm build

# 4. 运行测试（如果有）
npm test
# 或
pnpm test
```

### 后端异步编程规范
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

### 后端开发场景

#### 添加新的 Agent
1. 在 `app/agents/` 创建新文件
2. 继承 `BaseAgent` 抽象基类
3. 实现 `initialize()`, `execute()`, `cleanup()` 方法
4. 在 `deps.py` 添加依赖注入
5. 在路由中使用新 Agent

#### 扩展现有 Agent 功能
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

#### 添加新的 API 端点
1. 在 `app/api/v1/` 创建路由文件
2. 定义 Pydantic 模型（在 `app/schemas/`）
3. 使用依赖注入获取服务或 Agent
4. 在 `main.py` 注册路由

#### 添加新的 LLM 模型
1. 在 `.env` 添加对应的 API Key
2. 更新 `DEFAULT_MODEL` 或 `FALLBACK_MODELS`
3. LiteLLM 自动处理模型路由

### 前端开发场景

#### 添加新的 React 组件
1. 在 `src/components/` 或 `src/features/` 创建组件文件
2. 定义 Props 接口（TypeScript）
3. 实现组件逻辑和 UI
4. 导出组件（在 `index.ts` 中）
5. 在需要的地方导入使用

示例：创建一个新的 UI 组件
```typescript
// src/components/ui/CustomButton.tsx
import React from "react"
import { cn } from "@/lib/utils"

interface CustomButtonProps {
  children: React.ReactNode
  onClick?: () => void
  variant?: "primary" | "secondary"
  className?: string
}

export const CustomButton: React.FC<CustomButtonProps> = ({
  children,
  onClick,
  variant = "primary",
  className,
}) => {
  return (
    <button
      onClick={onClick}
      className={cn(
        "px-4 py-2 rounded-lg font-medium transition-colors",
        variant === "primary" && "bg-primary text-white hover:bg-primary/90",
        variant === "secondary" && "bg-secondary text-foreground hover:bg-secondary/80",
        className
      )}
    >
      {children}
    </button>
  )
}
```

#### 添加新的 API 调用
1. 在 `src/lib/api.ts` 添加 API 方法
2. 定义请求/响应类型（在 `src/types/index.ts`）
3. 在组件中使用 API 方法
4. 处理加载状态和错误

示例：
```typescript
// 1. 定义类型
export interface UserProfile {
  id: string
  name: string
  email: string
}

// 2. 添加 API 方法
export const userApi = {
  getProfile: async (): Promise<UserProfile> => {
    const response = await apiClient.get<UserProfile>("/api/v1/user/profile")
    return response.data
  }
}

// 3. 在组件中使用
const [profile, setProfile] = useState<UserProfile | null>(null)
const [loading, setLoading] = useState(false)

useEffect(() => {
  const fetchProfile = async () => {
    setLoading(true)
    try {
      const data = await userApi.getProfile()
      setProfile(data)
    } catch (error) {
      console.error("Failed to fetch profile:", error)
      toast.error("获取用户信息失败")
    } finally {
      setLoading(false)
    }
  }
  fetchProfile()
}, [])
```

#### 集成语音功能到新组件
如果需要在其他地方使用语音功能：

```typescript
import { VoiceRecorder, TTSPlayer } from "@/components/voice"

// 在任何组件中使用
<VoiceRecorder
  onTranscribed={(text) => {
    // 处理识别的文本
    console.log("User said:", text)
  }}
  language="zh"
/>

<TTSPlayer
  text="要朗读的文本"
  voice="zh-CN-XiaoxiaoNeural"
/>
```

#### 添加新的状态管理
如果需要新的全局状态（使用 Zustand）：

```typescript
// src/stores/settingsStore.ts
import { create } from "zustand"

interface SettingsStore {
  theme: "light" | "dark"
  language: string
  setTheme: (theme: "light" | "dark") => void
  setLanguage: (language: string) => void
}

export const useSettingsStore = create<SettingsStore>((set) => ({
  theme: "dark",
  language: "zh",
  setTheme: (theme) => set({ theme }),
  setLanguage: (language) => set({ language }),
}))

// 在组件中使用
const { theme, setTheme } = useSettingsStore()
```

### 后端 Memory 相关

#### 使用 Memory V2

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

### 后端测试策略
- 使用 pytest-asyncio 进行异步测试
- Mock 外部 API 调用（LLM、Embedding）
- 测试覆盖率目标: ≥ 80%
- AAA 模式: Arrange-Act-Assert

### 前端测试策略
- **单元测试**: 使用 Vitest (推荐) 或 Jest
- **组件测试**: React Testing Library
- **E2E 测试**: Playwright 或 Cypress (可选)
- **类型检查**: TypeScript 编译器（`tsc --noEmit`）
- **测试原则**:
  - 测试组件行为而非实现细节
  - Mock 外部 API 调用
  - 测试用户交互和事件处理
  - 确保可访问性（a11y）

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

### 前端构建失败
**问题**: `npm run build` 失败
检查:
1. 确保所有依赖已安装（`npm install`）
2. 检查 TypeScript 类型错误（`npx tsc --noEmit`）
3. 查看构建日志中的具体错误信息
4. 确保环境变量配置正确（`.env` 文件）

### 前端无法连接后端
**问题**: API 调用失败 `ERR_CONNECTION_REFUSED`
解决:
1. 确认后端服务已启动（`http://localhost:8000/health`）
2. 检查 API 基础 URL 配置（`VITE_API_BASE_URL`）
3. 检查 CORS 配置（后端允许前端域名）
4. 查看浏览器控制台和网络面板

### 语音功能不工作
**录音问题**:
- 检查麦克风权限是否已授权
- 确认浏览器支持 MediaRecorder API
- 查看浏览器控制台错误信息
- 确保使用 HTTPS 或 localhost

**TTS 播放问题**:
- 检查后端 TTS 服务是否启动
- 确认 API 返回音频数据
- 查看网络请求是否成功
- 检查浏览器音频播放权限

## 参考文档

### 后端文档

**API 服务**:
- **API 文档**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc
- **健康检查**: http://localhost:8000/health

**技术文档**:
- **Memory V2**: `app/agents/memory_v2/README.md`
- **本地 Embedding**: `docs/LOCAL_BGE_EMBEDDING.md`
- **Embedding 实现**: `docs/EMBEDDING_IMPLEMENTATION_SUMMARY.md`
- **代码质量标准**: `docs/code-quality-standards.md`
- **项目总结**: `docs/PROJECT_SUMMARY.md`
- **Memory V2 集成**: `docs/MEMORY_V2_INTEGRATION_SUMMARY.md`

### 前端文档

**应用访问**:
- **开发服务器**: http://localhost:5173
- **预览构建**: http://localhost:4173 (运行 `npm run preview` 后)

**技术文档**:
- **语音功能指南**: `frontend/VOICE_FEATURE_GUIDE.md` ⭐
- **语音实现总结**: `frontend/VOICE_IMPLEMENTATION_SUMMARY.md` ⭐
- **前端架构**: `frontend/README.md`
- **快速开始**: `frontend/QUICKSTART.md`
- **实现总结**: `frontend/IMPLEMENTATION_SUMMARY.md`

**组件文档**:
- **VoiceRecorder**: 语音录制和 ASR 集成（`src/components/voice/VoiceRecorder.tsx`）
- **TTSPlayer**: 文本转语音播放器（`src/components/voice/TTSPlayer.tsx`）
- **ChatInput**: 聊天输入框（`src/features/chat/ChatInput.tsx`）
- **MessageItem**: 消息显示组件（`src/features/chat/MessageItem.tsx`）

### 相关技术文档

**React 生态**:
- React 官方文档: https://react.dev
- TypeScript 文档: https://www.typescriptlang.org/docs
- Vite 文档: https://vitejs.dev
- shadcn/ui: https://ui.shadcn.com

**语音技术**:
- MediaRecorder API: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder
- Web Audio API: https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API

**后端技术**:
- FastAPI: https://fastapi.tiangolo.com
- Agno: https://docs.agno.com
- LiteLLM: https://docs.litellm.ai
