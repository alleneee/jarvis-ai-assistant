#!/bin/bash
# Jarvis 项目启动脚本

set -e

echo "🚀 Starting Jarvis AI Assistant..."

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "❌ 虚拟环境未找到，请先运行: uv venv"
    exit 1
fi

# 激活虚拟环境
source .venv/bin/activate

# 检查 .env 文件
if [ ! -f ".env" ]; then
    echo "⚠️  .env 文件未找到，请复制 .env.example 并配置"
    exit 1
fi

# 启动应用
echo "✅ 启动开发服务器..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
