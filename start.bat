@echo off
REM 智能文档聚类系统启动脚本 (Windows)

echo.
echo 🚀 启动智能文档聚类系统...
echo.

REM 检查是否在项目根目录
if not exist "README.md" (
    echo ❌ 错误: 请在项目根目录运行此脚本
    pause
    exit /b 1
)

REM 检查后端环境
echo 📦 检查后端环境...
cd backend

if not exist "venv" (
    echo 创建Python虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 检查依赖
if not exist "venv\.installed" (
    echo 安装后端依赖...
    pip install -r requirements.txt -q
    type nul > venv\.installed
)

REM 检查环境变量
if not exist ".env" (
    echo ⚠️  警告: 未找到.env文件
    echo 请复制.env.example为.env并填入你的豆包API Key
    echo.
    pause
)

cd ..

REM 检查前端环境
echo 📦 检查前端环境...
cd frontend

if not exist "node_modules" (
    echo 安装前端依赖...
    call npm install
)

cd ..

echo.
echo ✅ 环境检查完成！
echo.
echo 请选择启动方式:
echo 1) 启动后端服务
echo 2) 启动前端服务
echo 3) 同时启动前后端服务
echo.
set /p choice="请输入选项 (1/2/3): "

if "%choice%"=="1" (
    echo.
    echo 🚀 启动后端服务...
    cd backend
    call venv\Scripts\activate.bat
    python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
) else if "%choice%"=="2" (
    echo.
    echo 🚀 启动前端服务...
    cd frontend
    call npm run dev
) else if "%choice%"=="3" (
    echo.
    echo 🚀 同时启动前后端服务...
    echo.

    REM 启动后端（新窗口）
    start "Backend Server" cmd /k "cd backend && venv\Scripts\activate && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

    REM 等待后端启动
    timeout /t 3 /nobreak > nul

    REM 启动前端（新窗口）
    start "Frontend Server" cmd /k "cd frontend && npm run dev"

    echo.
    echo ✅ 服务启动成功！
    echo.
    echo 📱 前端地址: http://localhost:5173
    echo 🔧 后端地址: http://localhost:8000
    echo 📚 API文档: http://localhost:8000/docs
    echo.
    echo 请保持这两个窗口运行，关闭窗口将停止服务
    echo.
    pause
) else (
    echo 无效的选项
    pause
    exit /b 1
)
