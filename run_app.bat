@echo off
chcp 65001 > nul
title Tennis AI Coach (Local GPU)
pushd "%~dp0"
netstat -ano -p tcp | findstr /R /C:"127\.0\.0\.1:8000 .*LISTENING" >nul
if not errorlevel 1 (
    echo Tennis AI Coach is already running at http://127.0.0.1:8000 - opening browser...
    start "" "http://127.0.0.1:8000"
    popd
    exit /b 0
)
echo Starting Tennis AI Coach (Local GPU) at http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
call "%~dp0scripts\run_local_gpu.bat"
popd
pause
