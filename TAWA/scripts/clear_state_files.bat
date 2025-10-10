@echo off
echo Clearing state files to prevent processing historical records...
echo.

REM Create backup directory if it doesn't exist
if not exist "state\backup" mkdir "state\backup"
if not exist "reports\backup" mkdir "reports\backup"

REM Backup and clear checkpoint files
if exist "state\checkpoints.json" (
    echo Backing up checkpoints.json...
    copy "state\checkpoints.json" "state\backup\checkpoints_%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%.json"
    del "state\checkpoints.json"
    echo checkpoints.json cleared.
) else (
    echo checkpoints.json not found.
)

REM Backup and clear status files
if exist "reports\sap_status.json" (
    echo Backing up sap_status.json...
    copy "reports\sap_status.json" "reports\backup\sap_status_%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%.json"
    del "reports\sap_status.json"
    echo sap_status.json cleared.
) else (
    echo sap_status.json not found.
)

if exist "reports\ecq_sap_status.json" (
    echo Backing up ecq_sap_status.json...
    copy "reports\ecq_sap_status.json" "reports\backup\ecq_sap_status_%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%.json"
    del "reports\ecq_sap_status.json"
    echo ecq_sap_status.json cleared.
) else (
    echo ecq_sap_status.json not found.
)

echo.
echo State files cleared successfully!
echo You can now run loop2 with a clean state.
echo.
pause
