@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Khong tim thay Python trong .venv.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" run_local.py
if errorlevel 1 pause
