@echo off
REM ============================================================
REM  MAMP — Uninstaller (Windows)
REM ============================================================

setlocal

set "CLAUDE_DIR=%USERPROFILE%\.claude"

echo.
echo  Uninstalling MAMP from Claude Code...
echo.

REM Remove orchestrator
if exist "%CLAUDE_DIR%\skills\patch" (
    rmdir /S /Q "%CLAUDE_DIR%\skills\patch"
    echo   ^> Removed: skills/patch/
)

REM Remove sub-skills
for %%D in (patch-audit patch-impact patch-schedule patch-rollback patch-report) do (
    if exist "%CLAUDE_DIR%\skills\%%D" (
        rmdir /S /Q "%CLAUDE_DIR%\skills\%%D"
        echo   ^> Removed: skills/%%D/
    )
)

REM Remove agents
for %%F in ("%CLAUDE_DIR%\agents\patch-*.md") do (
    del /Q "%%F"
    echo   ^> Removed: agents\%%~nxF
)

echo.
echo   Done. MAMP has been removed from Claude Code.
echo   (workspace/ and scripts/ remain — delete manually if needed)
echo.

endlocal
