# 🚀 Jarvis 快速开始指南

## 前置条件

- Python 3.12+
- uv (推荐) 或 pip
- DeepSeek API Key

## 5 分钟快速启动

### 1. 安装 uv（如果还没有）

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 创建虚拟环境并安装依赖

```bash
cd jarvis

# 创建虚拟环境
uv venv

# 激活虚拟环境
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 安装依赖
make install
make dev  # 安装开发依赖（可选）
```

### 3. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的 DeepSeek API Key
# 使用你喜欢的编辑器（vim/nano/code 等）
vim .env
```

**必需修改**：
```bash
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx  # 填入你的真实 API Key
```

### 4. 启动应用

**方式一：使用 Makefile（推荐）**
```bash
make run
```

**方式二：使用启动脚本**
```bash
./run.sh
```

**方式三：直接使用 uvicorn**
```bash
uvicorn app.main:app --reload --port 8000
```

### 5. 验证安装

打开浏览器访问：
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health

或使用 curl：
```bash
curl http://localhost:8000/health
```

### 6. 测试 API

**方式一：使用测试脚本**
```bash
./test_api.sh
```

**方式二：手动测试**

非流式聊天：
```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，请介绍一下你自己",
    "stream": false
  }'
```

流式聊天：
```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "用 Python 写一个快速排序",
    "stream": true
  }'
```

## 常用命令

```bash
# 运行测试
make test

# 代码格式化
make format

# 代码检查
make lint

# 类型检查
make typecheck

# 运行所有检查
make check

# 清理临时文件
make clean

# 查看所有命令
make help
```

## Docker 部署（可选）

### 使用 Docker Compose

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

### 使用 Docker

```bash
# 构建镜像
docker build -t jarvis:latest .

# 运行容器
docker run -d \
  -p 8000:8000 \
  --env-file .env \
  --name jarvis-api \
  jarvis:latest

# 查看日志
docker logs -f jarvis-api

# 停止容器
docker stop jarvis-api
```

## 故障排除

### 问题 1: 虚拟环境未激活

**症状**: 提示找不到 uvicorn 或其他模块

**解决方案**:
```bash
source .venv/bin/activate  # 确保激活虚拟环境
which python               # 验证使用的是虚拟环境的 Python
```

### 问题 2: API Key 未配置

**症状**: 启动时提示 API Key 错误

**解决方案**:
```bash
# 确认 .env 文件存在
cat .env | grep DEEPSEEK_API_KEY

# 确保 API Key 正确且有效
```

### 问题 3: 端口被占用

**症状**: 提示端口 8000 已被使用

**解决方案**:
```bash
# 查找占用端口的进程
lsof -i :8000

# 使用其他端口启动
uvicorn app.main:app --reload --port 8001
```

### 问题 4: 依赖安装失败

**症状**: uv pip install 报错

**解决方案**:
```bash
# 升级 uv
uv self update

# 清理缓存
uv cache clean

# 重新安装
uv pip install -e .
```

## 下一步

- 📖 阅读 [README.md](README.md) 了解详细架构
- 📝 查看 [CLAUDE.md](CLAUDE.md) 了解开发规范
- 🧪 运行 `pytest` 查看测试用例
- 🔧 修改 `.env` 添加更多模型配置
- 🚀 开始开发你的 AI Agent！

## 获取帮助

- 查看 API 文档: http://localhost:8000/docs
- 查看健康状态: http://localhost:8000/health
- 运行测试: `make test`
- 查看日志: 检查应用启动时的控制台输出

## 技术支持

如有问题，请：
1. 检查本文档的故障排除部分
2. 查看项目 README.md
3. 提交 Issue 到项目仓库

祝你使用愉快！🎉
