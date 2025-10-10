@echo off
setlocal enabledelayedexpansion

REM Change this if your requirements file is not in the same folder
set REQUIREMENTS=requirements.txt

if not exist %REQUIREMENTS% (
    echo Requirements file not found: %REQUIREMENTS%
    exit /b 1
)

echo ============================
echo Installing packages one by one from %REQUIREMENTS%
echo ============================

for /F "usebackq tokens=* delims=" %%i in (%REQUIREMENTS%) do (
    set LINE=%%i
    REM Skip empty lines or comment lines
    if not "!LINE!"=="" if "!LINE:~0,1!" NEQ "#" (
        echo.
        echo >>> Installing: !LINE!
        pip install !LINE!
        if errorlevel 1 (
            echo !!! FAILED to install: !LINE!
            echo !LINE! >> failed_packages.txt
        ) else (
            echo SUCCESS: !LINE!
        )
    )
)

echo.
echo ============================
echo Installation complete
echo Failed packages (if any) are listed in failed_packages.txt
echo ============================

endlocal
pause