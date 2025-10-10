@echo off
REM TAWA Real Execution Script
REM This script runs the TAWA orchestrator against real SAP system

echo ========================================
echo TAWA Real Mode - Production Execution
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

REM Check if SAP GUI is running
tasklist /FI "IMAGENAME eq saplogon.exe" 2>NUL | find /I /N "saplogon.exe">NUL
if errorlevel 1 (
    echo [WARNING] SAP GUI (saplogon.exe) is not running
    echo Please ensure SAP GUI is started and you are logged in
    echo.
    set /p continue="Do you want to continue anyway? (y/n): "
    if /i not "%continue%"=="y" (
        echo [INFO] Execution cancelled by user
        pause
        exit /b 0
    )
)

echo [INFO] Starting TAWA in Real mode...
echo [WARNING] This will execute real SAP transactions!
echo [INFO] Make sure you have proper SAP permissions (LT11 transaction)
echo.

REM Confirmation prompt
set /p confirm="Are you sure you want to proceed with REAL SAP execution? (yes/no): "
if /i not "%confirm%"=="yes" (
    echo [INFO] Execution cancelled by user
    pause
    exit /b 0
)

REM Set Python path to include current directory
set PYTHONPATH=%CD%;%PYTHONPATH%

REM Step 1: Validate input data
echo.
echo [STEP 1] Validating input data...
python src\orchestrator_legacy\validate_input.py
if errorlevel 1 (
    echo.
    echo [ERROR] Data validation failed! Please fix the issues above before proceeding.
    echo.
    pause
    exit /b 1
)

echo.
echo [STEP 2] Running orchestrator against real SAP system...
echo [INFO] Monitor SAP GUI for any popup windows or error messages
echo.

REM Step 2: Run orchestrator in real mode
python -m src.orchestrators.main --run all

echo.
echo ========================================
echo Real Execution Completed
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

REM Ask user if they want to view SAP status
set /p view_status="Do you want to view SAP status report? (y/n): "
if /i "%view_status%"=="y" (
    echo.
    echo [INFO] Opening SAP status report...
    if exist "reports\sap_status.json" (
        type "reports\sap_status.json"
    ) else (
        echo [WARNING] No status report found
    )
)

echo.
echo [INFO] Execution completed. Check logs for any errors or warnings.
echo.
pause