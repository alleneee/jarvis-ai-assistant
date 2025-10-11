# Repository Guidelines

## 项目结构与模块划分

- `app/`：FastAPI 主程序，包含入口 `main.py`、统一配置 `config.py`、API 路由 `api/v1`、智能体实现 `agents/`、核心工具 `core/` 以及语音模块 `voice/`。
- `tests/`：Pytest 测试集合，与运行时代码一一对应（如 `test_agents/`、`test_api/`、`test_voice/`），异步基准夹具集中在 `conftest.py`。
- `models/`：FunASR、Kokoro 等语音模型资源文件。
- `docs/`：架构说明、升级记录、记忆系统设计等参考文档。

## 构建、测试与开发命令

- `uv pip install -e .`：在虚拟环境中安装运行时依赖。
- `uv pip install -e ".[dev]"`：额外安装开发工具（pytest、ruff、mypy）。
- `uvicorn app.main:app --reload --port 8000`：以热重载方式启动本地服务。
- `python -m app.main`：使用配置文件中的 host/port 直接启动服务。
- `ruff format . && ruff check --fix .`：统一格式并自动修复常见风格问题。
- `mypy app`：对应用模块执行严格静态类型检查。
- `pytest --cov=app --cov-report=term-missing`：运行测试并列出遗漏的覆盖率行。

## 代码风格与命名约定

- Python 3.12，4 空格缩进，逻辑行长度建议不超 100 字符（Ruff 已配置）。
- 所有公共接口都应提供类型注解和 Pydantic 模型字段说明。
- 遵循 SOLID 思路：类职责单一，方法尽量控制在 50 行以内。
- 日志语句需带 `extra` 信息（如 `request_id`），便于链路追踪。

## 测试规范

- 测试框架为 Pytest + `pytest-asyncio`，异步测试优先复用 `tests/conftest.py` 中的夹具。
- 文件命名 `test_*.py`、类命名 `Test*`、函数命名 `test_*`（与 `pyproject.toml` 一致）。
- 核心流程（聊天执行、记忆读写、语音链路）必须保持覆盖率，修改后请补充回归测试。

## 提交与 Pull Request 指南

- 推荐使用简洁祈使句提交信息（如 `fix: chat agent session reuse`），附带模块前缀能加速评审。
- 提交前务必通过格式化、静态检查、类型检查与相关测试。
- PR 描述需包含问题背景、解决方案、验证步骤；若改动 API/前端交互，附上日志或截图说明。

## 安全与配置提示

- `.env`、API 密钥（DeepSeek、Exa、DashScope）禁止入库，可参考 `.env.example` 配置本地环境。
- Memory V2 需 PostgreSQL + pgvector 支撑；缺失环境时保持优雅降级，勿在代码中硬编码连接信息。
