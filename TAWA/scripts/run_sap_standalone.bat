@echo off
REM SAP Standalone Script Runner
REM This batch file runs the standalone SAP script without requiring the xlsm file
REM Usage: run_sap_standalone.bat [input_file_path]

echo ========================================
echo SAP Standalone Script Runner
echo ========================================
echo.

REM Set default input file if not provided
if "%1"=="" (
    set INPUT_FILE=D:\File\AI\TAWA\data\inbox\input_data.xlsx
    echo No input file specified, using default: %INPUT_FILE%
) else (
    set INPUT_FILE=%1
    echo Using input file: %INPUT_FILE%
)

echo.
echo Starting SAP processing...
echo.

REM Run the standalone VBS script
cscript //nologo "%~dp0sap_standalone_script.vbs" "%INPUT_FILE%"

REM Check exit code
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo SAP processing completed successfully!
    echo ========================================
) else (
    echo.
    echo ========================================
    echo SAP processing failed with error code: %ERRORLEVEL%
    echo ========================================
)

echo.
pause
