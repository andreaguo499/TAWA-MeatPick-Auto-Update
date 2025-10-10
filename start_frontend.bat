@echo off
echo ========================================
echo    TAWA 前端启动脚本
echo ========================================
echo.

REM 检查Node.js
echo [1/3] 检查Node.js环境...
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo 错误: 未找到Node.js！
    echo 请先安装Node.js: https://nodejs.org/
    pause
    exit /b 1
)
echo ✓ Node.js环境正常

REM 切换到前端目录
echo [2/3] 切换到前端目录...
cd /d D:\File\AI\TAWA-main\frontend
echo ✓ 当前目录: %CD%

REM 检查依赖
echo [3/3] 检查前端依赖...
if not exist "node_modules" (
    echo 正在安装前端依赖...
    npm install
    if %errorlevel% neq 0 (
        echo 错误: 依赖安装失败！
        pause
        exit /b 1
    )
)
echo ✓ 前端依赖正常

REM 启动前端
echo.
echo ========================================
echo    前端服务启动中...
echo    访问 http://localhost:3000 查看应用
echo    按 Ctrl+C 停止服务
echo ========================================
echo.

npm start

echo.
echo 前端服务已停止
pause
