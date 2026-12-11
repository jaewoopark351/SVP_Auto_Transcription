@echo off
rem 20261210_kpopmodder: Run the GUI using this project's own Python.
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B -c "import webview" >nul 2>&1
    if not errorlevel 1 goto ready
)
call Install.cmd
if errorlevel 1 exit /b 1
:ready
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" -m autoscore.desktop %*
if errorlevel 1 (
    pause
    exit /b 1
)
