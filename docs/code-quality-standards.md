# 代码质量标准文档

## 概述

本文档定义了 Jarvis AI Assistant 项目的代码质量标准和格式化规范。所有开发者必须遵循这些标准以确保代码质量和一致性。

## 工具链

### 核心工具

- **Ruff**: 代码格式化和检查工具
- **pytest**: 测试框架
- **mypy**: 类型检查工具（可选）
- **uv**: 包管理和虚拟环境工具

## 代码格式化标准

### 1. 基本规则

| 规则 | 要求 | 说明 |
|------|------|------|
| 缩进 | 4 个空格 | 不使用 Tab |
| 行长度 | 88 字符 | Ruff 默认配置 |
| 引号 | 双引号 `"` | 优先使用双引号 |
| 导入排序 | isort 规则 | 自动排序和分组 |
| 尾随逗号 | 自动添加 | 多行结构 |
| 空行 | 标准间距 | 类前后 2 行，函数前后 1 行 |

### 2. 导入顺序规范

```python
# 1. 标准库导入
import logging
import os
from typing import List

# 2. 第三方库导入
from fastapi import FastAPI, Depends

# 3. 本地应用导入
from app.config import Settings
from app.services.llm_service import LLMService
```

### 3. 代码检查规则

启用的 Ruff 规则（`pyproject.toml`）:

```toml
[tool.ruff.lint]
select = [
    "E",   # pycodestyle errors - 编码风格错误
    "F",   # pyflakes - 语法错误
    "I",   # isort - 导入排序
    "W",   # pycodestyle warnings - 编码风格警告
    "UP",  # pyupgrade - Python 版本升级建议
    "B",   # flake8-bugbear - 常见错误模式
    "C4",  # flake8-comprehensions - 列表推导式优化
    "SIM", # flake8-simplify - 代码简化建议
]
```

## 开发工作流

### 日常开发流程

```bash
# 1. 修改代码
vim app/api/v1/chat.py

# 2. 格式化代码（自动修复）
uv run ruff format .

# 3. 检查代码质量（自动修复）
uv run ruff check . --fix

# 4. 运行测试
uv run pytest

# 5. 提交代码（所有检查通过后）
git add .
git commit -m "feat: add new feature"
git push
```

### Git 提交前检查清单

- [ ] 运行 `uv run ruff format .` 格式化代码
- [ ] 运行 `uv run ruff check . --fix` 修复代码问题
- [ ] 运行 `uv run pytest` 确保测试通过
- [ ] 运行 `uv run mypy app/` 类型检查（可选）
- [ ] 检查 git diff 确认变更符合预期

## IDE 配置

### VS Code 配置

创建 `.vscode/settings.json`:

```json
{
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true,
    "source.fixAll": true
  },
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true,
    "editor.rulers": [88]
  },
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.formatting.provider": "none"
}
```

**推荐扩展**:
- `charliermarsh.ruff` - Ruff 官方扩展
- `ms-python.python` - Python 官方扩展
- `ms-python.vscode-pylance` - Python 语言服务器

### PyCharm 配置

1. **安装 Ruff 插件**:
   - Settings → Plugins → 搜索 "Ruff" → 安装

2. **配置 External Tools**:
   - Settings → Tools → External Tools → 添加工具
   - Name: `Ruff Format`
   - Program: `uv`
   - Arguments: `run ruff format $FilePath$`
   - Working Directory: `$ProjectFileDir$`

3. **配置快捷键**:
   - Settings → Keymap → External Tools
   - 为 Ruff Format 和 Ruff Check 设置快捷键

## 常见问题和解决方案

### 1. 导入顺序问题

❌ **错误**:
```python
import os
from fastapi import FastAPI
import logging
from app.config import Settings
```

✅ **正确**:
```python
import logging
import os

from fastapi import FastAPI

from app.config import Settings
```

### 2. 行长度超限

❌ **错误**:
```python
def process_request(parameter1, parameter2, parameter3, parameter4, parameter5):
    result = some_very_long_function_name(parameter1, parameter2, parameter3)
    return result
```

✅ **正确**:
```python
def process_request(
    parameter1,
    parameter2,
    parameter3,
    parameter4,
    parameter5,
):
    result = some_very_long_function_name(
        parameter1,
        parameter2,
        parameter3,
    )
    return result
```

### 3. 引号不一致

❌ **错误**:
```python
message = 'Hello'
name = "World"
greeting = '''Hello World'''
```

✅ **正确**:
```python
message = "Hello"
name = "World"
greeting = """Hello World"""
```

### 4. 类型注解缺失

❌ **不推荐**:
```python
def process_data(data):
    return data.upper()
```

✅ **推荐**:
```python
def process_data(data: str) -> str:
    return data.upper()
```

## CI/CD 集成

### GitHub Actions 配置

创建 `.github/workflows/quality.yml`:

```yaml
name: Code Quality

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  quality:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install uv
        run: pip install uv

      - name: Install dependencies
        run: uv sync

      - name: Check code formatting
        run: uv run ruff format --check .

      - name: Check code quality
        run: uv run ruff check .

      - name: Run tests
        run: uv run pytest --cov=app --cov-report=term-missing

      - name: Type checking (optional)
        run: uv run mypy app/
        continue-on-error: true
```

### Pre-commit Hook

创建 `.git/hooks/pre-commit`:

```bash
#!/bin/bash

echo "Running code quality checks..."

# 格式化检查
uv run ruff format --check .
if [ $? -ne 0 ]; then
    echo "❌ Code formatting failed. Run: uv run ruff format ."
    exit 1
fi

# 代码检查
uv run ruff check .
if [ $? -ne 0 ]; then
    echo "❌ Code quality check failed. Run: uv run ruff check . --fix"
    exit 1
fi

# 运行测试
uv run pytest
if [ $? -ne 0 ]; then
    echo "❌ Tests failed. Fix the tests before committing."
    exit 1
fi

echo "✅ All checks passed!"
exit 0
```

## 代码质量指标

### 目标指标

| 指标 | 目标 | 说明 |
|------|------|------|
| 测试覆盖率 | ≥ 80% | 单元测试覆盖率 |
| 代码复杂度 | ≤ 10 | McCabe 复杂度 |
| 方法长度 | ≤ 50 行 | 单个方法代码行数 |
| 类长度 | ≤ 1000 行 | 单个类代码行数 |
| 导入数量 | ≤ 20 | 单文件导入语句数量 |
| 函数参数 | ≤ 7 | 单个函数参数数量 |

### 监控工具

- **Coverage.py**: 测试覆盖率报告
- **Ruff**: 代码质量检查
- **SonarQube**: 代码质量平台（可选）
- **CodeClimate**: 代码质量分析（可选）

## 异常情况处理

### 临时禁用规则

如果必须临时禁用某个规则，使用注释说明原因:

```python
# ruff: noqa: E501
very_long_line_that_cannot_be_broken = "This is an exceptionally long string that contains important information"

# 或针对特定规则
import some_module  # noqa: F401  # Used by plugin system
```

### 文件级禁用

在文件顶部添加:

```python
# ruff: noqa
"""
This file is auto-generated and should not be formatted.
"""
```

## 最佳实践建议

### 1. 代码可读性

- 使用有意义的变量名
- 添加适当的注释和文档字符串
- 保持函数单一职责
- 避免深层嵌套

### 2. 错误处理

- 使用自定义异常类
- 提供有意义的错误信息
- 记录异常日志
- 由中间件统一处理异常

### 3. 类型注解

- 所有公共 API 必须有类型注解
- 使用 `typing` 模块提供的类型
- 避免使用 `Any` 类型
- 使用 Pydantic 模型验证数据

### 4. 测试编写

- 遵循 AAA 模式（Arrange-Act-Assert）
- 每个测试只测试一个场景
- 使用有意义的测试名称
- 包含边界条件和异常情况

## 违规处理

### 级别定义

- **P0 - 阻断**: 必须立即修复，阻止合并
- **P1 - 严重**: 应该修复，可延迟合并
- **P2 - 警告**: 建议修复，不阻止合并
- **P3 - 提示**: 优化建议，可选修复

### 违规示例

| 违规类型 | 级别 | 示例 |
|---------|------|------|
| 格式化错误 | P0 | 代码未格式化 |
| 语法错误 | P0 | 未定义的变量 |
| 导入问题 | P1 | 未使用的导入 |
| 复杂度过高 | P1 | 函数复杂度 > 10 |
| 缺少类型注解 | P2 | 公共 API 无类型 |
| 代码重复 | P2 | 重复代码块 |

## 资源和参考

### 官方文档

- [Ruff 文档](https://docs.astral.sh/ruff/)
- [FastAPI 最佳实践](https://fastapi.tiangolo.com/tutorial/)
- [Python 类型注解](https://docs.python.org/3/library/typing.html)
- [pytest 文档](https://docs.pytest.org/)

### 内部文档

- [CLAUDE.md](../CLAUDE.md) - 项目开发指南
- [异常处理中间件](./middleware-refactoring.md) - 中间件重构文档
- [API 设计规范](./api-design.md) - API 设计最佳实践（待创建）

## 更新日志

| 日期 | 版本 | 变更内容 |
|------|------|---------|
| 2025-01-11 | 1.0.0 | 初始版本：定义代码质量标准 |

---

**维护者**: Development Team
**最后更新**: 2025-01-11
