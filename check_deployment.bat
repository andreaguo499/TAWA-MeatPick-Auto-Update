@echo off
chcp 65001 >nul
echo ========================================
echo    TAWA 部署环境快速检查
echo ========================================
echo.

set "ERRORS=0"
set "WARNINGS=0"

REM 检查 Python
echo [1/8] 检查 Python...
where python >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Python 已安装
    python --version
) else (
    echo ✗ Python 未找到
    echo   请从 https://www.python.org/downloads/ 下载安装
    set /a ERRORS+=1
)
echo.

REM 检查 Node.js
echo [2/8] 检查 Node.js...
where node >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Node.js 已安装
    node --version
) else (
    echo ✗ Node.js 未找到
    echo   请从 https://nodejs.org/ 下载安装
    set /a ERRORS+=1
)
echo.

REM 检查 npm
echo [3/8] 检查 npm...
where npm >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ npm 已安装
    npm --version
) else (
    echo ✗ npm 未找到
    set /a ERRORS+=1
)
echo.

REM 检查 MongoDB
echo [4/8] 检查 MongoDB...
where mongosh >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ MongoDB Shell (mongosh) 已安装
    mongosh --version 2>nul | findstr /C:"version"
) else (
    where mongo >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ MongoDB (legacy) 已安装
        mongo --version 2>nul | findstr /C:"version"
    ) else (
        echo ⚠ MongoDB 未找到
        echo   如果使用 MongoDB Atlas (云端)，可以忽略此警告
        set /a WARNINGS+=1
    )
)
echo.

REM 检查 Tesseract
echo [5/8] 检查 Tesseract OCR...
where tesseract >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Tesseract OCR 已安装
    tesseract --version 2>nul | findstr /C:"tesseract"
) else (
    echo ✗ Tesseract OCR 未找到
    echo   请从 https://github.com/UB-Mannheim/tesseract/wiki 下载安装
    set /a ERRORS+=1
)
echo.

REM 检查 .env 文件
echo [6/8] 检查配置文件...
if exist ".env" (
    echo ✓ .env 配置文件存在
    findstr /C:"GOOGLE_API_KEY" .env >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ GOOGLE_API_KEY 配置项存在
    ) else (
        echo ⚠ GOOGLE_API_KEY 配置项缺失
        set /a WARNINGS+=1
    )
    findstr /C:"MONGO_URL" .env >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ MONGO_URL 配置项存在
    ) else (
        echo ⚠ MONGO_URL 配置项缺失
        set /a WARNINGS+=1
    )
) else (
    echo ✗ .env 文件不存在
    echo   请在项目根目录创建 .env 文件
    set /a ERRORS+=1
)
echo.

REM 检查项目文件夹
echo [7/8] 检查项目结构...
if exist "api\main.py" (
    echo ✓ api/main.py 存在
) else (
    echo ✗ api/main.py 缺失
    set /a ERRORS+=1
)

if exist "frontend\package.json" (
    echo ✓ frontend/package.json 存在
) else (
    echo ✗ frontend/package.json 缺失
    set /a ERRORS+=1
)

if exist "input_pdfs" (
    echo ✓ input_pdfs 目录存在
) else (
    echo ✗ input_pdfs 目录缺失
    echo   运行: mkdir input_pdfs\processed
    set /a ERRORS+=1
)

if exist "gemini_output" (
    echo ✓ gemini_output 目录存在
) else (
    echo ⚠ gemini_output 目录缺失
    echo   运行: mkdir gemini_output
    set /a WARNINGS+=1
)
echo.

REM 检查依赖安装
echo [8/8] 检查依赖安装状态...
if exist "frontend\node_modules" (
    echo ✓ 前端依赖已安装 (node_modules 存在)
) else (
    echo ⚠ 前端依赖未安装
    echo   运行: cd frontend ^&^& npm install
    set /a WARNINGS+=1
)
echo.

REM 总结
echo ========================================
echo    检查结果摘要
echo ========================================
echo.
echo 错误: %ERRORS% 项
echo 警告: %WARNINGS% 项
echo.

if %ERRORS% equ 0 (
    if %WARNINGS% equ 0 (
        echo ✓ 所有检查通过！系统已准备就绪。
        echo.
        echo 接下来可以:
        echo   1. 启动后端: python run_api.py
        echo   2. 启动前端: cd frontend ^&^& npm start
        echo   3. 启动识别: python form_recognizer.py
    ) else (
        echo ⚠ 有 %WARNINGS% 个警告，建议检查并解决
    )
) else (
    echo ✗ 有 %ERRORS% 个错误，必须解决才能运行系统
    echo.
    echo 详细部署指南请查看:
    echo   - DEPLOYMENT_GUIDE.md (详细版)
    echo   - 快速部署步骤.md (快速版)
    echo.
    echo 或运行更详细的检查:
    echo   python check_deployment.py
)

echo.
echo ========================================
pause



