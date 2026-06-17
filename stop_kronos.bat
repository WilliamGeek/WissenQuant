@echo off
chcp 65001 >nul
echo ========================================
echo   Kronos Service - Stop and Free Memory
echo ========================================
echo.

:: === Step 1: Check if service is running ===
echo [1/3] Locating Kronos service...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8101 ^| findstr LISTENING') do (
    echo        Process found on port 8101 (PID: %%a)
)
echo.

:: === Step 2: Kill WSL2 Kronos process ===
echo [2/3] Stopping Kronos in WSL2...
wsl -d Debian -- bash -c "
    if [ -f /tmp/kronos_service.pid ]; then
        PID=\$(cat /tmp/kronos_service.pid)
        echo '        PID from file:' \$PID
        kill \$PID 2>/dev/null && echo '        Sent SIGTERM to' \$PID
        sleep 1
        kill -9 \$PID 2>/dev/null && echo '        Force killed' \$PID
    fi
    pkill -9 -f 'kronos_service' 2>/dev/null && echo '        Killed kronos_service processes'
    rm -f /tmp/kronos_service.pid
    echo '        PID file cleaned'
"

:: === Step 3: Verify and show GPU status ===
echo.
echo [3/3] Checking GPU memory...
timeout /t 2 /nobreak >nul

:: Check if port 8101 is still occupied
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8101 ^| findstr LISTENING 2^>nul') do (
    echo [93m        WARNING: Port 8101 still occupied by PID %%a[0m
    goto :port_check_done
)
echo        Port 8101 is now free.

:port_check_done
:: Display GPU memory status via WSL2 nvidia-smi
wsl -d Debian -- bash -c "nvidia-smi --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader 2>/dev/null" >nul 2>&1
if %errorlevel% equ 0 (
    echo.
    echo        GPU Memory Status:
    wsl -d Debian -- bash -c "nvidia-smi --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader,nounits | awk -F', ' '{printf \"        Used: %s MB / Free: %s MB / Total: %s MB\n\", \$1, \$2, \$3}'"
) else (
    echo        (nvidia-smi not available - GPU memory freed when process killed)
)

echo.
echo ========================================
echo   Kronos Service Stopped!
echo   GPU memory released.
echo.
echo   To restart, run: start_kronos.bat
echo ========================================
echo.

timeout /t 3 /nobreak >nul