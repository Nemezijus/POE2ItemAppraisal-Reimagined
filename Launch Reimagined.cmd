@echo off
cd /d "%~dp0"
where pythonw.exe >nul 2>nul
if errorlevel 1 (
  echo Python 3.10+ with Tk is required. See README.md
  pause
  exit /b 1
)
start "" pythonw.exe "%~dp0app.py"
