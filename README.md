# Jarvis AI Assistant

基于 FastAPI、LiteLLM 和 Agno 的现代化 AI 助手项目。

## 特性

- ✅ **现代技术栈**：Python 3.12+、FastAPI 0.115+、Agno 2.0+、LiteLLM 1.52+
- ✅ **Agno Agent 框架**：高性能 Agent 系统，~10,000x 快于 LangGraph
- ✅ **多模型支持**：通过 LiteLLM 适配 DeepSeek、OpenAI、Anthropic 等
- ✅ **Web 搜索**：集成 Exa 搜索工具，支持实时信息查询
- ✅ **流式响应**：支持 SSE 流式输出
- ✅ **类型安全**：完整的类型提示和 Pydantic 验证
- ✅ **代码质量**：Ruff 格式化、Mypy 类型检查、Pytest 测试
- ✅ **SOLID 原则**：方法 ≤50 行，类 ≤1000 行，清晰的职责分离

## 项目结构

```
jarvis/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理（Pydantic Settings）
│   ├── api/
│   │   ├── deps.py          # 依赖注入
│   │   └── v1/
│   │       └── chat.py      # 聊天 API 路由
│   ├── agents/
│   │   ├── base.py          # Agent 抽象基类
│   │   ├── chat_agent.py    # 聊天 Agent（Agno 2.0+）
│   │   └── orchestrator.py  # Agent 编排器（未来扩展）
│   ├── services/
│   │   ├── llm_service.py   # LLM 服务层（保留用于直接调用）
│   │   └── mcp_service.py   # MCP 服务（未来扩展）
│   ├── schemas/
│   │   └── chat.py          # 数据模型
│   └── core/
│       ├── exceptions.py    # 自定义异常
│       └── middleware.py    # 中间件
├── tests/
│   ├── conftest.py          # 测试配置
│   ├── test_agents/
│   │   └── test_chat_agent.py  # Agent 测试
│   └── test_services/
│       └── test_llm_service.py
├── pyproject.toml           # uv 项目配置
├── .env.example             # 环境变量模板
└── README.md
```

## 快速开始

### 1. 安装 uv（如果尚未安装）

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 创建项目环境

```bash
cd jarvis
uv venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows
```

### 3. 安装依赖

```bash
uv pip install -e .
uv pip install -e ".[dev]"  # 安装开发依赖
```

### 4. 配置环境变量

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

### 5. 运行应用

```bash
# 开发模式（热重载）
uvicorn app.main:app --reload --port 8000

# 或直接运行
python -m app.main
```

### 6. 访问 API 文档

打开浏览器访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- 健康检查: http://localhost:8000/health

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

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 必需 |
| `EXA_API_KEY` | Exa 搜索 API Key | 可选 |
| `DEFAULT_MODEL` | 默认使用的模型 | `deepseek/deepseek-chat` |
| `FALLBACK_MODELS` | 备用模型列表（逗号分隔） | 空 |
| `MAX_TOKENS` | 最大 token 数 | `4096` |
| `TEMPERATURE` | 温度参数 | `0.7` |
| `LITELLM_TIMEOUT` | 请求超时时间（秒） | `300` |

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

## 未来扩展

- [x] Exa 搜索工具集成
- [ ] Agent 编排器（`orchestrator.py`）
- [ ] 更多 MCP 工具（Filesystem、Database 等）
- [ ] 对话历史持久化（Redis/数据库）
- [ ] 用户认证和授权
- [ ] 速率限制
- [ ] 监控和指标（Prometheus）
- [ ] 容器化部署（Docker）

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
