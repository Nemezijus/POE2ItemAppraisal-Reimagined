@echo off
cd /d "%~dp0"
if not exist Pilot.exe (
  call build.cmd
  if errorlevel 1 (
    echo Cannot build the pilot. Check the Office WebView2 components and .NET Framework.
    pause
    exit /b 1
  )
)
start "" "%CD%\Pilot.exe"

