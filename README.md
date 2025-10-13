# Jarvis AI Assistant

全栈 AI 助手项目，包含后端 API 服务和前端 Web 界面，支持文字和语音交互。

## 特性

### 核心功能
- ✅ **全栈架构**：FastAPI 后端 + React 前端，完整的 Web 应用
- ✅ **语音交互**：支持语音输入（ASR）和语音播放（TTS）
- ✅ **现代 UI**：基于 React 18 + TypeScript + shadcn/ui 的精美界面
- ✅ **流式响应**：实时打字效果，支持 SSE 流式输出
- ✅ **Markdown 渲染**：代码高亮、表格、列表等丰富格式支持

### 后端技术
- ✅ **现代技术栈**：Python 3.12+、FastAPI 0.115+、Agno 2.0+、LiteLLM 1.52+
- ✅ **Agno Agent 框架**：高性能 Agent 系统，~10,000x 快于 LangGraph
- ✅ **多模型支持**：通过 LiteLLM 适配 DeepSeek、OpenAI、Anthropic 等
- ✅ **Web 搜索**：集成 Exa 搜索工具，支持实时信息查询
- ✅ **智能记忆**：Memory V2 系统，LLM 事实抽取 + 向量检索
- ✅ **语音处理**：FunASR（语音识别）+ Edge TTS/Kokoro TTS（语音合成）

### 前端技术
- ✅ **React 18.3+**：现代化前端框架，Hooks + TypeScript
- ✅ **Vite 5.1+**：快速构建工具，HMR 热更新
- ✅ **shadcn/ui**：精美的 UI 组件库（Radix UI + Tailwind CSS）
- ✅ **Zustand**：轻量级状态管理
- ✅ **类型安全**：完整的 TypeScript 类型定义

### 代码质量
- ✅ **类型安全**：完整的类型提示和 Pydantic 验证
- ✅ **代码质量**：Ruff 格式化、Mypy 类型检查、Pytest 测试
- ✅ **SOLID 原则**：方法 ≤50 行，类 ≤1000 行，清晰的职责分离

## 项目结构

```
jarvis/
├── app/                           # 后端代码
│   ├── main.py                    # FastAPI 应用入口
│   ├── config.py                  # 统一配置管理
│   ├── api/v1/                    # API 路由
│   │   ├── chat.py                # 聊天 API
│   │   └── voice.py               # 语音 API
│   ├── agents/                    # Agent 系统
│   │   ├── base.py                # Agent 基类
│   │   ├── chat_agent.py          # 聊天 Agent（Agno）
│   │   ├── memory/                # 简单记忆（对话历史）
│   │   └── memory_v2/             # 智能记忆（LLM + 向量检索）
│   ├── voice/                     # 语音处理模块
│   │   ├── funasr.py              # FunASR 语音识别
│   │   ├── silero_vad.py          # Silero VAD 语音检测
│   │   ├── edge_tts.py            # Edge TTS 语音合成
│   │   └── kokoro_tts.py          # Kokoro TTS（本地）
│   └── core/                      # 核心组件
│       ├── embeddings.py          # Embedding 模型
│       ├── llm_wrapper.py         # LLM 客户端
│       └── exceptions.py          # 异常定义
├── frontend/                      # 前端代码
│   ├── src/
│   │   ├── main.tsx               # React 应用入口
│   │   ├── App.tsx                # 根组件
│   │   ├── components/
│   │   │   ├── ui/                # shadcn/ui 基础组件
│   │   │   └── voice/             # 语音交互组件
│   │   │       ├── VoiceRecorder.tsx  # 语音录制
│   │   │       └── TTSPlayer.tsx      # TTS 播放
│   │   ├── features/chat/         # 聊天功能
│   │   │   ├── ChatInput.tsx      # 聊天输入（集成语音）
│   │   │   └── MessageItem.tsx    # 消息显示（集成 TTS）
│   │   ├── lib/api.ts             # API 客户端
│   │   ├── stores/                # Zustand 状态管理
│   │   └── types/                 # TypeScript 类型定义
│   ├── package.json               # npm 配置
│   └── vite.config.ts             # Vite 配置
├── docs/                          # 文档
│   ├── LOCAL_BGE_EMBEDDING.md     # 本地 Embedding 配置
│   ├── FRONTEND_ARCHITECTURE.md   # 前端架构说明
│   └── PROJECT_COMPLETE_SUMMARY.md # 项目总结
├── tests/                         # 后端测试
├── pyproject.toml                 # Python 项目配置
├── .env.example                   # 环境变量模板
├── start-dev.sh                   # 一键启动脚本
└── README.md
```

## 快速开始

### 方式一：一键启动（推荐）

```bash
./start-dev.sh
```

这会自动启动后端和前端服务：
- 🔧 后端 API: http://localhost:8000
- 🎨 前端界面: http://localhost:5173
- 📚 API 文档: http://localhost:8000/docs

### 方式二：手动启动

#### 后端服务

1. **安装 uv**（如果尚未安装）
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **创建虚拟环境**
   ```bash
   cd jarvis
   uv venv
   source .venv/bin/activate  # macOS/Linux
   ```

3. **安装依赖**
   ```bash
   uv pip install -e .
   uv pip install -e ".[dev]"  # 开发依赖
   ```

4. **配置环境变量**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，填入你的 API Key
   vim .env
   ```

   **必需配置**：
   ```bash
   DEEPSEEK_API_KEY=your-deepseek-api-key-here
   ```

   **可选配置**（启用 Web 搜索）：
   ```bash
   EXA_API_KEY=your-exa-api-key-here  # https://exa.ai/ 获取
   ```

5. **启动后端**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

#### 前端服务

1. **进入前端目录**
   ```bash
   cd frontend
   ```

2. **安装依赖**
   ```bash
   npm install
   ```

3. **启动前端**
   ```bash
   npm run dev
   ```

### 访问应用

- **前端界面**: http://localhost:5173
  - 💬 文字聊天：直接输入消息
  - 🎤 语音输入：点击麦克风按钮录音
  - 🔊 语音播放：点击 AI 回复的播放按钮
- **后端 API 文档**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **健康检查**: http://localhost:8000/health

## 功能演示

### 文字聊天
1. 在输入框输入消息
2. 按 Enter 或点击发送按钮
3. 实时流式输出 AI 回复
4. 支持 Markdown 格式（代码、表格、列表等）

### 语音交互
1. **语音输入**：
   - 点击输入框旁的麦克风图标 🎤
   - 授权浏览器麦克风权限（首次使用）
   - 开始说话
   - 点击停止按钮结束录音
   - 自动识别为文字并发送

2. **语音播放**：
   - AI 回复后，消息右下角显示播放按钮 🔊
   - 点击播放按钮朗读 AI 回复
   - 播放时可点击停止
   - 音频自动缓存（相同内容不重复生成）

### 浏览器兼容性
- ✅ Chrome 49+（推荐）
- ✅ Edge 79+
- ✅ Firefox 25+
- ✅ Safari 14.1+
- ⚠️ 语音录制需要 HTTPS 或 localhost

## API 使用示例

### 非流式聊天

```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，请介绍一下你自己",
    "stream": false
  }'
```

响应：
```json
{
  "response": "你好！我是 Jarvis，一个基于 AI 的智能助手...",
  "model_used": "deepseek/deepseek-chat",
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 50,
    "total_tokens": 60
  },
  "finish_reason": "stop"
}
```

### 流式聊天

```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "用 Python 写一个快速排序",
    "stream": true
  }'
```

响应（SSE 流）：
```
data: {"content":"当然","finish_reason":null,"model_used":"deepseek/deepseek-chat"}
data: {"content":"可以","finish_reason":null,"model_used":"deepseek/deepseek-chat"}
data: {"content":"！","finish_reason":"stop","model_used":"deepseek/deepseek-chat"}
data: [DONE]
```

## 开发

### 代码格式化

```bash
ruff format .
ruff check --fix .
```

### 类型检查

```bash
mypy app
```

### 运行测试

```bash
pytest
pytest --cov=app --cov-report=html  # 生成覆盖率报告
```

### 测试单个文件

```bash
pytest tests/test_services/test_llm_service.py -v
```

## 配置说明

### 环境变量

查看 `.env.example` 了解所有可配置项。主要配置：

#### LLM 配置
| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 必需 |
| `DEFAULT_MODEL` | 默认使用的模型 | `deepseek/deepseek-chat` |
| `FALLBACK_MODELS` | 备用模型列表（逗号分隔） | 空 |
| `MAX_TOKENS` | 最大 token 数 | `4096` |
| `TEMPERATURE` | 温度参数 | `0.7` |
| `LITELLM_TIMEOUT` | 请求超时时间（秒） | `300` |

#### 语音配置
| 变量 | 说明 | 默认值 |
|------|------|--------|
| `VOICE__ASR_ENABLED` | 启用语音识别 | `true` |
| `VOICE__ASR_DEVICE` | ASR 设备 (cpu/cuda/mps) | `cpu` |
| `VOICE__VAD_ENABLED` | 启用语音活动检测 | `true` |
| `VOICE__TTS_ENABLED` | 启用语音合成 | `true` |
| `VOICE__TTS_ENGINE` | TTS 引擎 (edge/kokoro) | `edge` |

#### Memory V2 配置（可选）
| 变量 | 说明 | 默认值 |
|------|------|--------|
| `POSTGRES_URL` | PostgreSQL 数据库 URL | 可选 |
| `MEMORY_V2_CONFIG__EMBEDDING_TYPE` | Embedding 类型 (api/local) | `local` |
| `MEMORY_V2_CONFIG__BGE_MODEL_PATH` | 本地 BGE 模型路径 | `models/bge` |

#### 其他配置
| 变量 | 说明 | 默认值 |
|------|------|--------|
| `EXA_API_KEY` | Exa 搜索 API Key | 可选 |

### 添加其他模型

在 `.env` 中添加对应的 API Key：

```bash
# OpenAI
OPENAI_API_KEY=your-openai-key
FALLBACK_MODELS=gpt-4o-mini,claude-3-5-sonnet-20241022

# Anthropic
ANTHROPIC_API_KEY=your-anthropic-key
```

LiteLLM 会自动处理模型路由。

### 测试 Exa 搜索集成

如果配置了 `EXA_API_KEY`，可以运行测试脚本：

```bash
source .venv/bin/activate
python test_exa_search.py
```

测试脚本会验证：
1. ✅ Agent 能否使用 Exa 搜索最新信息
2. ✅ Agent 能否正常回答不需要搜索的问题
3. ✅ 未配置 Exa 时的降级行为

## 架构设计

### Agno 2.0+ 集成

项目使用 Agno 2.0+ 作为 Agent 框架，具有以下优势：

- **高性能**: Agent 创建时间 ~2μs，比 LangGraph 快 ~10,000x
- **低内存**: 平均使用 ~3.75 KiB，比 LangGraph 少 ~50x
- **内置功能**: 自带内存、会话管理、工具集成
- **LiteLLM 集成**: 通过 `agno.models.litellm` 直接支持多模型
- **Exa 搜索工具**: 通过 `agno.tools.exa.ExaTools` 实现网络搜索

### SOLID 原则应用

1. **单一职责原则（SRP）**
   - `ChatAgent`: 仅负责对话管理，内部使用 Agno Agent
   - `BaseAgent`: 仅定义 Agent 生命周期接口
   - `deps.py`: 仅负责依赖注入

2. **开闭原则（OCP）**
   - `BaseAgent`: 抽象基类，便于扩展新的 Agent 类型
   - 异常体系：层次化设计，便于添加新异常类型

3. **里氏替换原则（LSP）**
   - 所有 Agent 都继承自 `BaseAgent`，可互相替换

4. **接口隔离原则（ISP）**
   - 每个模块只依赖它需要的接口

5. **依赖倒置原则（DIP）**
   - 通过依赖注入实现松耦合
   - 依赖抽象（Settings、BaseAgent）而非具体实现

### 代码质量保证

- ✅ 每个方法不超过 50 行
- ✅ 每个类不超过 1000 行
- ✅ 完整的类型提示
- ✅ 异步优先（async/await）
- ✅ 完善的错误处理
- ✅ 详细的 docstring

## 技术亮点

### 语音交互系统
- **前端录制**：MediaRecorder API + 音频增强（回声消除、噪声抑制）
- **后端识别**：FunASR 高性能语音识别，支持中英文
- **语音检测**：Silero VAD 实时语音活动检测
- **语音合成**：Edge TTS（云端）+ Kokoro TTS（本地）双引擎
- **音频缓存**：LRU 缓存策略，避免重复生成
- **性能优化**：MPS/CUDA/CPU 自适应加速

### Memory V2 智能记忆
- **事实抽取**：使用 LLM 自动从对话中提取事实
- **向量检索**：PostgreSQL + pgvector 语义搜索
- **本地 Embedding**：支持 BGE 模型，免费无限制
- **变更追踪**：软删除和历史记录管理
- **优雅降级**：数据库不可用时自动禁用

### 前端架构
- **组件化设计**：可复用的 Voice 组件
- **状态管理**：Zustand 轻量级状态管理
- **类型安全**：完整的 TypeScript 类型系统
- **UI 组件**：shadcn/ui 现代化组件库
- **流式渲染**：实时打字效果和 Markdown 渲染

## 文档资源

### 完整文档
- 📖 [CLAUDE.md](./CLAUDE.md) - 开发者指南（包含前后端架构）
- 📖 [前端架构文档](./docs/FRONTEND_ARCHITECTURE.md)
- 📖 [语音功能指南](./frontend/VOICE_FEATURE_GUIDE.md)
- 📖 [本地 Embedding 配置](./docs/LOCAL_BGE_EMBEDDING.md)
- 📖 [项目完整总结](./docs/PROJECT_COMPLETE_SUMMARY.md)

### API 文档
- 📚 Swagger UI: http://localhost:8000/docs
- 📚 ReDoc: http://localhost:8000/redoc

## 未来扩展

- [x] Exa 搜索工具集成
- [x] Memory V2 智能记忆系统
- [x] 语音交互功能（ASR + TTS）
- [x] 前端 Web 界面
- [x] 本地 Embedding 模型支持
- [ ] 移动端适配
- [ ] 多用户支持和认证
- [ ] 对话历史云端同步
- [ ] 更多 MCP 工具集成
- [ ] 容器化部署（Docker）
- [ ] 监控和日志系统

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
