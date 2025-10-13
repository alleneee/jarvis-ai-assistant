#!/bin/bash

# Jarvis AI Assistant - 开发环境启动脚本

set -e

echo "🚀 启动 Jarvis AI Assistant 开发环境"
echo ""

# 检查 Python 虚拟环境
if [ ! -d ".venv" ]; then
    echo "❌ 未找到 Python 虚拟环境，请先运行: uv venv"
    exit 1
fi

# 启动后端服务（后台运行）
echo "📡 启动后端服务..."
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
echo "✅ 后端服务已启动 (PID: $BACKEND_PID) - http://localhost:8000"

# 等待后端启动
echo "⏳ 等待后端服务就绪..."
sleep 3

# 启动前端服务
echo ""
echo "🎨 启动前端服务..."
cd frontend
npm run dev &
FRONTEND_PID=$!
echo "✅ 前端服务已启动 (PID: $FRONTEND_PID) - http://localhost:5173"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Jarvis AI Assistant 已启动！"
echo ""
echo "📱 前端界面: http://localhost:5173"
echo "🔧 后端 API:  http://localhost:8000"
echo "📚 API 文档:  http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 等待用户中断
trap "echo ''; echo '🛑 停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

# 保持脚本运行
wait
