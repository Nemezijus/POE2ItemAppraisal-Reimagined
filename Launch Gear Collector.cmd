@echo off
cd /d "%~dp0GearCollector"
if not exist Collector.exe (
  call build.cmd
  if errorlevel 1 (
    echo Cannot build the collector. Check the Office WebView2 components and .NET Framework.
    pause
    exit /b 1
  )
)
start "" "%CD%\Collector.exe"

