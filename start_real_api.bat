@echo off
echo ========================================
echo    TAWA 真实API模式启动脚本
echo ========================================
echo.

REM 激活虚拟环境
echo [1/4] 激活Python虚拟环境...
cd /d D:\File\AI
if not exist "TAWAenv\Scripts\activate.bat" (
    echo 错误: 虚拟环境 TAWAenv 不存在！
    echo 请确保虚拟环境路径正确：D:\File\AI\TAWAenv
    pause
    exit /b 1
)
call TAWAenv\Scripts\activate
echo ✓ 虚拟环境已激活

REM 设置API模式为database
echo [2/4] 设置API模式为database...
set API_MODE=database
echo ✓ API_MODE=database

REM 切换到项目目录
echo [3/4] 切换到项目目录...
cd /d D:\File\AI\TAWA-main
echo ✓ 当前目录: %CD%

REM 启动API
echo [4/4] 启动后端API (Database模式)...
echo.
echo ========================================
echo    API服务启动中...
echo    访问 http://localhost:8000/ 查看状态
echo    按 Ctrl+C 停止服务
echo ========================================
echo.

python run_api.py

echo.
echo API服务已停止
pause
