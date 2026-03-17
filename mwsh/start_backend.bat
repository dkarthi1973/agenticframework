@echo off
REM Proactive Middleware Self-Healing Platform - Backend Startup Script

echo.
echo ============================================================
echo Proactive Middleware Self-Healing Platform
echo FastAPI Backend Server
echo ============================================================
echo.

REM Create data directory if it doesn't exist
if not exist "data" mkdir data
if not exist "logs" mkdir logs

REM Start the FastAPI server
echo Starting FastAPI server on http://127.0.0.1:8000
echo.
echo Press Ctrl+C to stop the server
echo.

cd /d "%~dp0"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir backend --reload-dir frontend

pause
