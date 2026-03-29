@echo off
REM CrewAI Customer Support System - Run Script for Windows
REM This script starts both backend and frontend in separate terminals

echo.
echo ============================================================================
echo CrewAI Customer Support System - Starting
echo ============================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.12+ from https://www.python.org
    pause
    exit /b 1
)

echo [1/4] Checking dependencies...
python -m pip list | findstr /i "copilot-sdk fastapi streamlit" >nul 2>&1
if errorlevel 1 (
    echo [2/4] Installing dependencies...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
) else (
    echo [2/4] Dependencies already installed
)

echo.
echo [3/4] Starting Backend API (Port 8003)...
echo.
start "CrewAI Backend" cmd /k python backend.py

REM Wait for backend to start
timeout /t 3 /nobreak

echo.
echo [4/4] Starting Frontend (Port 8501)...
echo.
start "CrewAI Frontend" cmd /k streamlit run frontend.py

echo.
echo ============================================================================
echo CrewAI Customer Support System - Started Successfully!
echo ============================================================================
echo.
echo Backend API:  http://localhost:8003
echo Frontend UI:  http://localhost:8501
echo API Docs:     http://localhost:8003/docs
echo.
echo Press any key to close this window...
pause
