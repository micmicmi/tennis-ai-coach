@echo off
chcp 65001 > nul
title Tennis AI Coach (Local GPU)
pushd "%~dp0"
netstat -ano -p tcp | findstr /R /C:"127\.0\.0\.1:8000 .*LISTENING" >nul
if not errorlevel 1 (
    powershell -NoProfile -Command "try { $h = Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2; if ($h.live_ready) { exit 0 } else { exit 2 } } catch { exit 3 }" >nul 2>&1
    if not errorlevel 1 (
        echo Tennis AI Coach Local GPU is already running at http://127.0.0.1:8000 - opening browser...
        start "" "http://127.0.0.1:8000"
        popd
        exit /b 0
    )
    echo Port 8000 has a non-GPU or stale server - restarting in Local TensorRT FP16 mode...
    powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }" >nul 2>&1
    timeout /t 1 /nobreak >nul
)
echo Starting Tennis AI Coach (Local GPU) at http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
call "%~dp0scripts\run_local_gpu.bat"
popd
pause
