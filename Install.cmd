@echo off
rem 20261210_kpopmodder: Start the project-local installer.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0scripts\install.ps1" %*
if errorlevel 1 (
    pause
    exit /b 1
)
