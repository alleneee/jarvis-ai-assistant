#!/bin/bash
# API 快速测试脚本

set -e

API_URL="http://localhost:8000"

echo "🧪 Testing Jarvis API..."
echo ""

# 测试健康检查
echo "1️⃣ Testing health endpoint..."
curl -s "${API_URL}/health" | jq .
echo ""

# 测试根路径
echo "2️⃣ Testing root endpoint..."
curl -s "${API_URL}/" | jq .
echo ""

# 测试非流式聊天
echo "3️⃣ Testing non-stream chat..."
curl -s -X POST "${API_URL}/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，请用一句话介绍你自己",
    "stream": false
  }' | jq .
echo ""

# 测试流式聊天
echo "4️⃣ Testing stream chat..."
curl -s -X POST "${API_URL}/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "数到 5",
    "stream": true
  }'
echo ""

echo "✅ All tests completed!"
