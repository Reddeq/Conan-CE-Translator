@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m ce_translator gui
) else (
    python -m ce_translator gui
)
if errorlevel 1 pause
