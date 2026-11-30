@echo off
rem Collect domestic expo schedules -> output\ (xlsx + html)
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [!] Run setup.bat first.
    pause
    exit /b 1
)
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" -m expo.main
if errorlevel 1 (
    echo [!] Some sources failed. See logs folder.
)
start "" "output"
timeout /t 5 >nul
