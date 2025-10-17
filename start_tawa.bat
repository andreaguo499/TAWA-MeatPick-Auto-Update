@echo off
title TAWA Launcher
chcp 65001 >nul

echo ================================================
echo           TAWA System Startup
echo ================================================
echo.
echo Starting all services...
echo.

REM Start Backend API
echo [1/3] Starting Backend API...
start "TAWA Backend API" cmd /k "cd /d D:\File\AI && call TAWAenv\Scripts\activate && cd /d D:\File\AI\TAWA-main && set API_MODE=database && python run_api.py"
timeout /t 2 >nul

REM Start Frontend
echo [2/3] Starting Frontend...
start "TAWA Frontend" cmd /k "cd /d D:\File\AI\TAWA-main\frontend && npm start"
timeout /t 2 >nul

REM Start Form Recognizer
echo [3/3] Starting Form Recognizer...
start "TAWA OCR Recognizer" cmd /k "cd /d D:\File\AI && call TAWAenv\Scripts\activate && cd /d D:\File\AI\TAWA-main && python form_recognizer.py"

echo.
echo ================================================
echo ✓ All services started!
echo ================================================
echo.
echo   Backend API:  http://localhost:8000
echo   API Docs:     http://localhost:8000/docs
echo   Frontend App: http://localhost:3000
echo   Recognizer:   Running in separate window
echo.
echo All services are running in separate windows
echo Closing this window will not stop the services
echo.
timeout /t 5
exit


