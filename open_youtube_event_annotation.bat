@echo off
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" -u "%~dp0scripts\annotate_youtube_events.py" 02 --start-frame 390
if errorlevel 1 (
  echo.
  echo The annotation tool could not start. Please share the error above.
  pause
)
