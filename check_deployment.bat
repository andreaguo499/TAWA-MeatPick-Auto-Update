@echo off
chcp 65001 >nul
echo ========================================
echo    TAWA Deployment Environment Quick Check
echo ========================================
echo.

set "ERRORS=0"
set "WARNINGS=0"

REM Check Python
echo [1/8] Checking Python...
where python >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Python installed
    python --version
) else (
    echo ✗ Python not found
    echo   Download and install from https://www.python.org/downloads/
    set /a ERRORS+=1
)
echo.

REM Check Node.js
echo [2/8] Checking Node.js...
where node >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Node.js installed
    node --version
) else (
    echo ✗ Node.js not found
    echo   Download and install from https://nodejs.org/
    set /a ERRORS+=1
)
echo.

REM Check npm
echo [3/8] Checking npm...
where npm >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ npm installed
    npm --version
) else (
    echo ✗ npm not found
    set /a ERRORS+=1
)
echo.

REM Check MongoDB
echo [4/8] Checking MongoDB...
where mongosh >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ MongoDB Shell (mongosh) installed
    mongosh --version 2>nul | findstr /C:"version"
) else (
    where mongo >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ MongoDB (legacy) installed
        mongo --version 2>nul | findstr /C:"version"
    ) else (
        echo ⚠ MongoDB not found
        echo   If using MongoDB Atlas (cloud), this warning can be ignored
        set /a WARNINGS+=1
    )
)
echo.

REM Check Tesseract
echo [5/8] Checking Tesseract OCR...
where tesseract >nul 2>nul
if %errorlevel% equ 0 (
    echo ✓ Tesseract OCR installed
    tesseract --version 2>nul | findstr /C:"tesseract"
) else (
    echo ✗ Tesseract OCR not found
    echo   Download and install from https://github.com/UB-Mannheim/tesseract/wiki
    set /a ERRORS+=1
)
echo.

REM Check .env file
echo [6/8] Checking configuration files...
if exist ".env" (
    echo ✓ .env configuration file exists
    findstr /C:"GOOGLE_API_KEY" .env >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ GOOGLE_API_KEY configuration exists
    ) else (
        echo ⚠ GOOGLE_API_KEY configuration missing
        set /a WARNINGS+=1
    )
    findstr /C:"MONGO_URL" .env >nul 2>nul
    if %errorlevel% equ 0 (
        echo ✓ MONGO_URL configuration exists
    ) else (
        echo ⚠ MONGO_URL configuration missing
        set /a WARNINGS+=1
    )
) else (
    echo ✗ .env file does not exist
    echo   Please create .env file in project root directory
    set /a ERRORS+=1
)
echo.

REM Check project folders
echo [7/8] Checking project structure...
if exist "api\main.py" (
    echo ✓ api/main.py exists
) else (
    echo ✗ api/main.py missing
    set /a ERRORS+=1
)

if exist "frontend\package.json" (
    echo ✓ frontend/package.json exists
) else (
    echo ✗ frontend/package.json missing
    set /a ERRORS+=1
)

if exist "input_pdfs" (
    echo ✓ input_pdfs directory exists
) else (
    echo ✗ input_pdfs directory missing
    echo   Run: mkdir input_pdfs\processed
    set /a ERRORS+=1
)

if exist "gemini_output" (
    echo ✓ gemini_output directory exists
) else (
    echo ⚠ gemini_output directory missing
    echo   Run: mkdir gemini_output
    set /a WARNINGS+=1
)
echo.

REM Check dependency installation
echo [8/8] Checking dependency installation status...
if exist "frontend\node_modules" (
    echo ✓ Frontend dependencies installed (node_modules exists)
) else (
    echo ⚠ Frontend dependencies not installed
    echo   Run: cd frontend ^&^& npm install
    set /a WARNINGS+=1
)
echo.

REM Summary
echo ========================================
echo    Check Results Summary
echo ========================================
echo.
echo Errors: %ERRORS% item(s)
echo Warnings: %WARNINGS% item(s)
echo.

if %ERRORS% equ 0 (
    if %WARNINGS% equ 0 (
        echo ✓ All checks passed! System is ready.
        echo.
        echo Next steps:
        echo   1. Start backend: python run_api.py
        echo   2. Start frontend: cd frontend ^&^& npm start
        echo   3. Start recognizer: python form_recognizer.py
    ) else (
        echo ⚠ %WARNINGS% warning(s) detected, recommend checking and resolving
    )
) else (
    echo ✗ %ERRORS% error(s) detected, must be resolved before running the system
    echo.
    echo For detailed deployment guide, see:
    echo   - DEPLOYMENT_GUIDE.md (detailed version)
    echo   - 快速部署步骤.md (quick version)
    echo.
    echo Or run more detailed check:
    echo   python check_deployment.py
)

echo.
echo ========================================
pause



