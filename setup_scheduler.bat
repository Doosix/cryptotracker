@echo off
REM ══════════════════════════════════════════════════════════
REM  BTC Price Tracker - Windows Task Scheduler Setup
REM  This script creates a scheduled task to run at 9:00 AM IST daily
REM ══════════════════════════════════════════════════════════

echo.
echo  ========================================
echo   BTC Price Tracker - Scheduler Setup
echo  ========================================
echo.

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python is not installed or not in PATH!
    echo  Please install Python from https://python.org
    pause
    exit /b 1
)

REM Get full path to Python
for /f "delims=" %%i in ('where python') do set PYTHON_PATH=%%i

echo  Python: %PYTHON_PATH%
echo  Script: %SCRIPT_DIR%btc_tracker.py
echo  Schedule: Daily at 9:00 AM
echo.

REM Create the scheduled task
echo  Creating scheduled task...
schtasks /create ^
    /tn "BTC_Daily_Price_Tracker" ^
    /tr "\"%PYTHON_PATH%\" \"%SCRIPT_DIR%btc_tracker.py\"" ^
    /sc daily ^
    /st 09:00 ^
    /rl HIGHEST ^
    /f

if errorlevel 1 (
    echo.
    echo  [ERROR] Failed to create scheduled task.
    echo  Try running this script as Administrator.
) else (
    echo.
    echo  [SUCCESS] Scheduled task created!
    echo  - Task Name: BTC_Daily_Price_Tracker
    echo  - Runs: Daily at 9:00 AM
    echo  - You can view it in Task Scheduler
    echo.
    echo  To remove: schtasks /delete /tn "BTC_Daily_Price_Tracker" /f
)

echo.
pause
