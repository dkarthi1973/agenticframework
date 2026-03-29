@echo off
REM ============================================================
REM  MAMP — Middleware Patch Intelligence Installer (Windows)
REM  Copies skill files to Claude Code's ~/.claude/ directory
REM ============================================================

setlocal enabledelayedexpansion

echo.
echo  ============================================================
echo   MAMP — Middleware Patch Intelligence
echo   Multi-Agent Middleware Automation Platform
echo   Claude Code Skills + Subagents Installer
echo  ============================================================
echo.

REM Detect Claude home directory
set "CLAUDE_DIR=%USERPROFILE%\.claude"

if not exist "%CLAUDE_DIR%" (
    echo [INFO] Creating Claude home directory: %CLAUDE_DIR%
    mkdir "%CLAUDE_DIR%"
)

REM Create subdirectories
if not exist "%CLAUDE_DIR%\skills" mkdir "%CLAUDE_DIR%\skills"
if not exist "%CLAUDE_DIR%\agents" mkdir "%CLAUDE_DIR%\agents"

echo [STEP 1/5] Installing main orchestrator...
if not exist "%CLAUDE_DIR%\skills\patch" mkdir "%CLAUDE_DIR%\skills\patch"
copy /Y "patch\SKILL.md" "%CLAUDE_DIR%\skills\patch\SKILL.md" >nul
if %errorlevel% equ 0 (
    echo   ^> OK: patch/SKILL.md installed
) else (
    echo   ^> ERROR: Failed to copy patch/SKILL.md
    exit /b 1
)

echo [STEP 2/5] Installing sub-skills...
for %%D in (patch-audit patch-impact patch-schedule patch-rollback patch-report) do (
    if exist "skills\%%D" (
        if not exist "%CLAUDE_DIR%\skills\%%D" mkdir "%CLAUDE_DIR%\skills\%%D"
        copy /Y "skills\%%D\SKILL.md" "%CLAUDE_DIR%\skills\%%D\SKILL.md" >nul
        echo   ^> OK: skills/%%D/SKILL.md installed
    ) else (
        echo   ^> WARN: skills/%%D not found, skipping
    )
)

echo [STEP 3/5] Installing parallel subagents...
for %%F in (agents\patch-*.md) do (
    copy /Y "%%F" "%CLAUDE_DIR%\agents\" >nul
    echo   ^> OK: %%F installed
)

echo [STEP 4/5] Setting up workspace directory...
if not exist "workspace" mkdir workspace
echo   ^> OK: workspace/ created

echo [STEP 5/5] Checking Python dependencies...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   ^> WARN: Python not found in PATH. Scripts will not run.
    echo   ^> Install Python 3.11+ from https://python.org
) else (
    python -c "import reportlab" >nul 2>&1
    if %errorlevel% neq 0 (
        echo   ^> INFO: Installing reportlab for PDF support...
        pip install reportlab --quiet
        if %errorlevel% equ 0 (
            echo   ^> OK: reportlab installed
        ) else (
            echo   ^> WARN: reportlab install failed. PDF reports unavailable.
        )
    ) else (
        echo   ^> OK: reportlab already installed
    )
)

echo.
echo  ============================================================
echo   Installation Complete!
echo  ============================================================
echo.
echo  Skills installed to : %CLAUDE_DIR%\skills\
echo  Agents installed to : %CLAUDE_DIR%\agents\
echo.
echo  Available commands in Claude Code:
echo    /patch audit PROD     - Full 5-agent risk audit
echo    /patch audit DEV      - Development environment audit
echo    /patch impact apache  - Component impact analysis
echo    /patch schedule PROD  - Generate patch window plan
echo    /patch rollback PROD  - Generate rollback plan
echo    /patch report PROD    - Executive PDF report
echo    /patch help           - Show all commands
echo.
echo  Quick start:
echo    1. Open Claude Code: claude
echo    2. Type: /patch audit DEV
echo.
echo  To run Python scripts directly:
echo    python scripts\scan_middleware.py --env DEV --mode demo
echo    python scripts\check_dependencies.py
echo    python scripts\generate_report.py --env DEV --format both
echo.

endlocal
