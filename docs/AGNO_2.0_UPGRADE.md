# Agno 2.0+ 升级说明

## 📝 升级概述

本次升级将项目从 Agno 0.1.0 升级到 Agno 2.0.11，采用最新的 Agno Agent API。

## ✨ 主要变更

### 1. 依赖升级
- ✅ `agno>=0.1.0` → `agno>=2.0.11`
- ✅ 直接使用 Agno 内置的 LiteLLM 集成

### 2. 代码架构调整

#### ChatAgent 重构
**之前** (使用独立的 LLMService):
```python
class ChatAgent(BaseAgent):
    def __init__(self, settings: Settings, llm_service: LLMService):
        self.llm_service = llm_service
        # 手动处理 LLM 调用
```

**现在** (使用 Agno Agent):
```python
from agno import Agent, RunOutput
from agno.models.litellm import LiteLLM

class ChatAgent(BaseAgent):
    def __init__(self, settings: Settings):
        super().__init__(settings)
        self._agent: Agent | None = None

    async def initialize(self):
        model = LiteLLM(
            id=self.settings.default_model,
            api_key=self.settings.deepseek_api_key,
        )
        self._agent = Agent(
            model=model,
            markdown=True,
            telemetry=False,
        )
```

#### API 依赖注入简化
**之前**:
```python
async def get_chat_agent(
    settings: Settings | None = None,
    llm_service: LLMService | None = None,
) -> AsyncIterator[ChatAgent]:
    if llm_service is None:
        llm_service = get_llm_service(settings)
    agent = ChatAgent(settings, llm_service)
```

**现在**:
```python
async def get_chat_agent(
    settings: Settings | None = None,
) -> AsyncIterator[ChatAgent]:
    agent = ChatAgent(settings)  # 直接使用，无需 LLMService
```

### 3. 性能提升

根据 Agno 官方数据：
- **Agent 创建速度**: ~2μs (比 LangGraph 快 ~10,000x)
- **内存占用**: ~3.75 KiB (比 LangGraph 少 ~50x)
- **内置功能**: 自带内存管理、会话管理、工具集成

### 4. 新增测试

创建了专门的 Agent 测试文件：
- `tests/test_agents/test_chat_agent.py`: ChatAgent 完整测试用例
- 测试初始化、验证、对话历史、资源清理等

## 🔧 迁移步骤

### 1. 安装新依赖
```bash
uv pip install -e .
```

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env，添加 DEEPSEEK_API_KEY
```

### 3. 运行测试
```bash
# 运行所有测试
pytest

# 运行 Agent 测试
pytest tests/test_agents/test_chat_agent.py -v
```

### 4. 启动服务
```bash
uvicorn app.main:app --reload --port 8000
```

## 📚 API 变更

### 同步调用
```python
# 使用 Agno 的 arun 方法
response: RunOutput = await self._agent.arun(user_message)
content = response.content or ""
```

### 流式调用
```python
# 使用 Agno 的流式 API
async for chunk in self._agent.arun(user_message, stream=True):
    content = chunk.content or ""
    yield StreamChunk(content=content, ...)
```

### 使用信息提取
```python
# 从 response.metrics 中提取
if hasattr(response, "metrics") and response.metrics:
    usage = UsageInfo(
        prompt_tokens=response.metrics.get("input_tokens", 0),
        completion_tokens=response.metrics.get("output_tokens", 0),
        total_tokens=response.metrics.get("total_tokens", 0),
    )
```

## ✅ 验证清单

- [x] 依赖更新到 Agno 2.0.11
- [x] ChatAgent 重构完成
- [x] API 依赖注入简化
- [x] 测试用例更新
- [x] README 文档更新
- [ ] 实际 API 调用测试
- [ ] 流式响应测试
- [ ] 性能基准测试

## 🚀 下一步

1. 使用真实 API key 测试功能
2. 运行完整的集成测试
3. 性能对比测试
4. 考虑添加 MCP 工具集成

## 📖 参考资料

- [Agno 官方文档](https://docs.agno.com/)
- [Agno GitHub](https://github.com/agno-agi/agno)
- [Agno 2.0 发布说明](https://workos.com/blog/agno-the-agent-framework-for-python-teams)
