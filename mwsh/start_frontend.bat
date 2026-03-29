@echo off
REM Proactive Middleware Self-Healing Platform - Frontend Startup Script

echo.
echo ============================================================
echo Proactive Middleware Self-Healing Platform
echo Streamlit Dashboard
echo ============================================================
echo.

REM Check if backend is running
echo Checking if backend is running on http://127.0.0.1:8000...
echo.

timeout /t 2 /nobreak

REM Start the Streamlit dashboard
echo Starting Streamlit dashboard...
echo.

cd /d "%~dp0"
streamlit run frontend/app.py --server.port 8501 --server.address 127.0.0.1

pause
