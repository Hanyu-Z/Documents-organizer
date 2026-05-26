#!/bin/bash

# 智能文档聚类系统 - 后端启动脚本（简单模式）

cd "$(dirname "$0")"

echo "🚀 启动后端服务器..."
echo ""

# 激活虚拟环境
source venv/bin/activate

# 启动服务器（不使用reload模式）
echo "✅ 后端服务启动中..."
echo "📍 API文档: http://localhost:8000/docs"
echo "📍 API地址: http://localhost:8000"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
