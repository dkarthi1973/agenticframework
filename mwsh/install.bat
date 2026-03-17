@echo off
REM Proactive Middleware Self-Healing Platform - Installation Script
REM This script installs all required Python dependencies

echo.
echo ============================================================
echo Proactive Middleware Self-Healing Platform
echo Installation Script
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.13 from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python found. Installing dependencies...
echo.

REM Install required packages
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Installation completed successfully!
echo ============================================================
echo.
echo Next steps:
echo 1. Run start_backend.bat to start the FastAPI server
echo 2. Run start_frontend.bat to start the Streamlit dashboard
echo.
pause
