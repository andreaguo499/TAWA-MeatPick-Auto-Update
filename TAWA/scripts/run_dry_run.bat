@echo off
REM TAWA Dry Run Script
REM This script runs the TAWA orchestrator in dry-run mode for testing

echo ========================================
echo TAWA Dry Run Mode - Testing Execution
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ and ensure it's in your PATH
    pause
    exit /b 1
)

REM Check if we're in the correct directory
if not exist "src\orchestrators\main.py" (
    echo [ERROR] Please run this script from the TAWA project root directory
    echo Current directory: %CD%
    pause
    exit /b 1
)

echo [INFO] Starting TAWA in Dry Run mode...
echo [INFO] This will simulate SAP calls without connecting to real SAP
echo.

REM Set Python path to include current directory
set PYTHONPATH=%CD%;%PYTHONPATH%

REM Run orchestrator in dry-run mode
python -m src.orchestrators.main --dry-run --run all

echo.
echo ========================================
echo Dry Run Execution Completed
echo ========================================
echo.
echo Check the following files for results:
echo - logs\run_log.csv (detailed execution log)
echo - reports\sap_status.json (status summary)
echo - state\checkpoints.json (processed items)
echo.

REM Ask user if they want to view results
set /p view_results="Do you want to view the execution log? (y/n): "
if /i "%view_results%"=="y" (
    echo.
    echo [INFO] Opening execution log...
    if exist "logs\run_log.csv" (
        type "logs\run_log.csv"
    ) else (
        echo [WARNING] No execution log found
    )
)

echo.
echo [INFO] Dry run completed. Check logs for any errors or warnings.
echo.
pause