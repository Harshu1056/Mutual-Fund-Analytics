@echo off
title Bluestock Fintech - Mutual Fund Analytics Platform
color 0B
echo ============================================================================
echo   BLUESTOCK FINTECH - MUTUAL FUND ANALYTICS PLATFORM (ONE-CLICK START)
echo ============================================================================
echo.

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

echo [1/2] Running complete ETL, SQLite DB, Metrics, Risk Analytics ^& Exports...
python run_project.py %*
if errorlevel 1 (
    echo.
    echo [ERROR] Pipeline failed. Review the error output above.
    pause
    exit /b 1
)

pause
