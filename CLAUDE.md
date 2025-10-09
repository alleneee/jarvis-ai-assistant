# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个基于 Python 的 AI 助手项目，支持语音和文字交互，集成主流大模型和 MCP 工具。

**核心技术栈**
- **Python**: 3.12
- **包管理**: uv
- **Web 框架**: FastAPI
- **大模型适配**: LiteLLM（默认使用 DeepSeek）
- **Agent 框架**: Agno 2.0
- **开发原则**: SOLID，方法 ≤50 行，类 ≤1000 行

## 环境管理

### 项目初始化
```bash
# 创建项目（如果尚未创建）
uv init

# 添加核心依赖
uv add fastapi uvicorn[standard] litellm agno pydantic-settings

# 添加开发依赖
uv add --dev pytest pytest-asyncio httpx ruff mypy
```

### 常用命令
```bash
# 同步依赖
uv sync

# 运行开发服务器
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 运行测试
uv run pytest

# 运行特定测试文件
uv run pytest tests/test_agents.py

# 运行特定测试用例
uv run pytest tests/test_agents.py::test_agent_initialization -v

# 代码格式化
uv run ruff format .

# 代码检查
uv run ruff check . --fix

# 类型检查
uv run mypy app/
```

## 推荐项目结构

```
jarvis/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   ├── api/                 # API 路由层
│   │   ├── __init__.py
│   │   ├── deps.py          # 依赖注入
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── chat.py      # 聊天相关端点
│   │   │   ├── voice.py     # 语音相关端点
│   │   │   └── tools.py     # 工具相关端点
│   ├── agents/              # Agent 层（Agno）
│   │   ├── __init__.py
│   │   ├── base.py          # Agent 基类
│   │   ├── chat_agent.py    # 聊天 Agent
│   │   └── orchestrator.py  # Agent 编排器
│   ├── services/            # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── llm_service.py   # LiteLLM 服务
│   │   ├── voice_service.py # 语音处理服务
│   │   └── mcp_service.py   # MCP 工具管理
│   ├── models/              # 数据模型（数据库）
│   │   ├── __init__.py
│   │   └── session.py
│   ├── schemas/             # Pydantic 模式（请求/响应）
│   │   ├── __init__.py
│   │   ├── chat.py
│   │   └── voice.py
│   └── core/                # 核心功能
│       ├── __init__.py
│       ├── exceptions.py    # 自定义异常
│       └── middleware.py    # 中间件
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # pytest 配置
│   ├── test_agents/
│   ├── test_services/
│   └── test_api/
├── pyproject.toml
├── .env.example
└── CLAUDE.md
```

## FastAPI 最佳实践

### 路由组织
```python
# app/api/v1/chat.py
from fastapi import APIRouter, Depends
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import LLMService

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    llm_service: LLMService = Depends(get_llm_service)
):
    """保持路由处理器简洁，复杂逻辑放到 service 层"""
    return await llm_service.process_chat(request)
```

### 依赖注入
```python
# app/api/deps.py
from typing import Annotated
from fastapi import Depends
from app.services.llm_service import LLMService

async def get_llm_service() -> LLMService:
    """依赖工厂，支持测试时替换"""
    return LLMService()

LLMServiceDep = Annotated[LLMService, Depends(get_llm_service)]
```

### 配置管理
```python
# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # LiteLLM 配置
    default_model: str = "deepseek/deepseek-chat"
    deepseek_api_key: str

    # API 配置
    api_v1_prefix: str = "/api/v1"

    class Config:
        env_file = ".env"

settings = Settings()
```

### 异步编程
- 所有 I/O 操作使用 `async/await`
- 数据库操作、HTTP 请求、大模型调用都应该是异步的
- 避免在异步函数中使用阻塞调用

## LiteLLM 集成最佳实践

### 服务层设计
```python
# app/services/llm_service.py
from litellm import acompletion
from typing import AsyncIterator

class LLMService:
    """LLM 服务，统一管理模型调用"""

    async def chat(
        self,
        messages: list[dict],
        model: str = "deepseek/deepseek-chat",
        stream: bool = False
    ) -> str | AsyncIterator[str]:
        """
        统一的聊天接口

        支持的模型格式：
        - deepseek/deepseek-chat
        - openai/gpt-4
        - anthropic/claude-3-opus
        """
        if stream:
            return self._stream_chat(messages, model)

        response = await acompletion(
            model=model,
            messages=messages,
            temperature=0.7
        )
        return response.choices[0].message.content

    async def _stream_chat(
        self,
        messages: list[dict],
        model: str
    ) -> AsyncIterator[str]:
        """流式响应处理"""
        async for chunk in await acompletion(
            model=model,
            messages=messages,
            stream=True
        ):
            if content := chunk.choices[0].delta.content:
                yield content
```

### 模型配置策略
```python
# app/config.py
class LLMConfig(BaseSettings):
    # 主模型
    primary_model: str = "deepseek/deepseek-chat"

    # Fallback 链
    fallback_models: list[str] = [
        "openai/gpt-3.5-turbo",
        "anthropic/claude-3-haiku"
    ]

    # API Keys
    deepseek_api_key: str
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
```

### 错误处理
```python
from litellm.exceptions import APIError, Timeout, RateLimitError

async def safe_llm_call(messages: list[dict]) -> str:
    """带重试和降级的 LLM 调用"""
    models = [settings.primary_model] + settings.fallback_models

    for model in models:
        try:
            return await acompletion(model=model, messages=messages)
        except RateLimitError:
            continue  # 尝试下一个模型
        except Timeout:
            continue
        except APIError as e:
            if "context_length" in str(e):
                # 处理上下文长度超限
                messages = truncate_messages(messages)
                continue

    raise Exception("All models failed")
```

## Agno Agent 框架实践

### Agent 基类设计
```python
# app/agents/base.py
from abc import ABC, abstractmethod
from agno import Agent
from typing import Any

class BaseAgent(ABC):
    """Agent 基类，遵循单一职责原则"""

    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self._agent: Agent | None = None

    @abstractmethod
    async def initialize(self) -> None:
        """初始化 Agent（加载工具、配置等）"""
        pass

    @abstractmethod
    async def execute(self, input: Any) -> Any:
        """执行 Agent 任务"""
        pass

    async def cleanup(self) -> None:
        """清理资源"""
        pass
```

### MCP 工具集成
```python
# app/agents/chat_agent.py
from agno import Agent
from app.services.mcp_service import MCPService

class ChatAgent(BaseAgent):
    """聊天 Agent，集成 MCP 工具"""

    async def initialize(self) -> None:
        mcp_service = MCPService()
        tools = await mcp_service.load_tools()

        self._agent = Agent(
            name="chat_assistant",
            model=self.llm_service,
            tools=tools,
            instructions="""你是一个智能助手，可以使用工具完成任务。
            保持回复简洁明了。"""
        )

    async def execute(self, message: str) -> str:
        """执行对话任务，长度控制在 50 行内"""
        if not self._agent:
            await self.initialize()

        response = await self._agent.run(message)
        return self._format_response(response)

    def _format_response(self, response: Any) -> str:
        """辅助方法：格式化响应"""
        # 实现细节...
        return str(response)
```

### Agent 编排
```python
# app/agents/orchestrator.py
from typing import Protocol

class IAgent(Protocol):
    """Agent 接口协议（依赖倒置）"""
    async def execute(self, input: Any) -> Any: ...

class AgentOrchestrator:
    """Agent 编排器，协调多个 Agent 协作"""

    def __init__(self):
        self._agents: dict[str, IAgent] = {}

    def register_agent(self, name: str, agent: IAgent) -> None:
        """注册 Agent"""
        self._agents[name] = agent

    async def route(self, task_type: str, input: Any) -> Any:
        """根据任务类型路由到对应 Agent"""
        agent = self._agents.get(task_type)
        if not agent:
            raise ValueError(f"Unknown task type: {task_type}")
        return await agent.execute(input)
```

## SOLID 原则应用指南

### Single Responsibility（单一职责）
- 每个类/模块只负责一个功能领域
- `LLMService` 只负责模型调用，不处理业务逻辑
- `ChatAgent` 只负责对话，不处理语音识别

### Open/Closed（开闭原则）
- 使用抽象基类和协议定义接口
- 新增模型支持通过配置实现，不修改 `LLMService` 代码
- 新增 Agent 类型继承 `BaseAgent`，不修改编排器

### Liskov Substitution（里氏替换）
- 所有 `BaseAgent` 子类可互相替换
- 使用 `IAgent` 协议类型，不依赖具体实现

### Interface Segregation（接口隔离）
- 定义小而专注的协议，避免臃肿接口
- `IAgent`、`ILLMProvider`、`IMCPTool` 各司其职

### Dependency Inversion（依赖倒置）
- 高层模块（Agent）依赖抽象（`ILLMProvider`）
- 低层模块（`LLMService`）实现抽象
- 通过依赖注入组装

## 代码规模控制策略

### 方法不超过 50 行
- 复杂逻辑拆分为多个辅助方法（private 方法以 `_` 开头）
- 使用提前返回减少嵌套
- 提取公共逻辑为独立函数

### 类不超过 1000 行
- 按职责拆分类（如 `ChatAgent` 和 `VoiceAgent` 分离）
- 使用组合而非继承
- 提取工具函数到独立模块

### 示例
```python
# ❌ 不好：方法过长
async def process_request(self, request):
    # 50+ 行的复杂逻辑...
    pass

# ✅ 好：拆分为多个方法
async def process_request(self, request):
    validated = self._validate_request(request)
    result = await self._call_agent(validated)
    return self._format_response(result)

def _validate_request(self, request):
    # 验证逻辑
    pass

async def _call_agent(self, data):
    # Agent 调用
    pass

def _format_response(self, result):
    # 格式化
    pass
```

## 测试指南

### 测试结构
```python
# tests/conftest.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.fixture
def mock_llm_service():
    """Mock LLM 服务用于测试"""
    # 返回 Mock 对象
    pass
```

### 测试示例
```python
# tests/test_services/test_llm_service.py
import pytest
from app.services.llm_service import LLMService

@pytest.mark.asyncio
async def test_llm_service_chat():
    service = LLMService()
    response = await service.chat([
        {"role": "user", "content": "Hello"}
    ])
    assert isinstance(response, str)
    assert len(response) > 0
```

## 环境变量配置

创建 `.env` 文件（参考 `.env.example`）：
```bash
# LiteLLM 配置
DEFAULT_MODEL=deepseek/deepseek-chat
DEEPSEEK_API_KEY=your_deepseek_key

# 可选的其他模型
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key

# 应用配置
API_V1_PREFIX=/api/v1
DEBUG=true
```

## 性能优化建议

1. **异步优先**: 所有 I/O 操作使用异步
2. **连接池**: LiteLLM 自动管理，但注意并发限制
3. **缓存策略**: 对重复请求使用缓存（Redis/内存）
4. **流式响应**: 长文本生成使用 streaming
5. **资源清理**: Agent 使用后调用 `cleanup()`

## 安全注意事项

1. **API Key 管理**: 永远不要硬编码，使用环境变量
2. **输入验证**: 使用 Pydantic 模型验证所有输入
3. **速率限制**: 使用 FastAPI 中间件限制请求频率
4. **错误信息**: 生产环境不暴露内部错误详情
5. **CORS 配置**: 根据实际需求配置跨域策略

## 常见问题

### LiteLLM 模型切换
```python
# 动态切换模型
await llm_service.chat(messages, model="openai/gpt-4")
```

### Agent 状态管理
```python
# 使用会话 ID 管理对话状态
agent_state = await session_manager.get_state(session_id)
```

### MCP 工具调试
```bash
# 启用详细日志
uv run uvicorn app.main:app --reload --log-level debug
```
