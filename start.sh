#!/bin/bash

# 智能文档聚类系统启动脚本

echo "🚀 启动智能文档聚类系统..."
echo ""

# 检查是否在项目根目录
if [ ! -f "README.md" ]; then
    echo "❌ 错误: 请在项目根目录运行此脚本"
    exit 1
fi

# 清理可能被占用的端口
echo "🧹 清理端口..."
lsof -ti:8000 | xargs kill -9 2>/dev/null
lsof -ti:5173 | xargs kill -9 2>/dev/null
lsof -ti:5174 | xargs kill -9 2>/dev/null
echo "✅ 端口清理完成"
echo ""

# 检查后端环境
echo "📦 检查后端环境..."
cd backend

if [ ! -d "venv" ]; then
    echo "创建Python虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 检查依赖
if [ ! -f "venv/.installed" ]; then
    echo "安装后端依赖..."
    pip install -r requirements.txt -q
    touch venv/.installed
fi

# 检查环境变量
if [ ! -f ".env" ]; then
    echo "⚠️  警告: 未找到.env文件"
    echo "请复制.env.example为.env并填入你的豆包API Key"
    echo ""
    read -p "按Enter继续或Ctrl+C退出..."
fi

cd ..

# 检查前端环境
echo "📦 检查前端环境..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "安装前端依赖..."
    npm install
fi

cd ..

echo ""
echo "✅ 环境检查完成！"
echo ""
echo "请选择启动方式:"
echo "1) 启动后端服务"
echo "2) 启动前端服务"
echo "3) 同时启动前后端服务"
echo ""
read -p "请输入选项 (1/2/3): " choice

case $choice in
    1)
        echo ""
        echo "🚀 启动后端服务..."
        cd backend
        source venv/bin/activate
        python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
        ;;
    2)
        echo ""
        echo "🚀 启动前端服务..."
        cd frontend
        npm run dev
        ;;
    3)
        echo ""
        echo "🚀 同时启动前后端服务..."
        echo ""

        # 启动后端（使用简单启动脚本）
        cd backend
        source venv/bin/activate
        python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/backend.log 2>&1 &
        BACKEND_PID=$!
        cd ..

        # 等待后端启动
        sleep 3

        # 启动前端
        cd frontend
        npm run dev > /tmp/frontend.log 2>&1 &
        FRONTEND_PID=$!
        cd ..

        echo ""
        echo "✅ 服务启动成功！"
        echo ""
        echo "📱 前端地址: http://localhost:5173"
        echo "🔧 后端地址: http://localhost:8000"
        echo "📚 API文档: http://localhost:8000/docs"
        echo ""
        echo "💡 提示: 如果前端端口被占用，会自动切换到5174"
        echo ""
        echo "按 Ctrl+C 停止所有服务"

        # 等待用户中断
        trap "echo ''; echo '🛑 停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo '✅ 服务已停止'; exit 0" INT

        # 保持脚本运行
        wait
        ;;
    *)
        echo "无效的选项"
        exit 1
        ;;
esac
