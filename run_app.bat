@echo off
chcp 65001 > nul
title Tennis AI Coach
pushd "%~dp0"
netstat -ano -p tcp | findstr /R /C:"127\.0\.0\.1:8010 .*LISTENING" >nul
if not errorlevel 1 (
    echo Port 8010 is already in use. The application may already be running.
    echo To load updated code, close its existing server window and run this file again.
    echo If the port is used by another application, close that application first.
    popd
    pause
    exit /b 1
)
echo Starting Tennis AI Coach at http://127.0.0.1:8010 ...
start "" "http://127.0.0.1:8010"
if exist ".\.venv\Scripts\python.exe" (
    ".\.venv\Scripts\python.exe" serve.py
) else (
    python serve.py
)
popd
pause
