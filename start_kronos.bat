@echo off
chcp 65001 >nul
echo ========================================
echo   Kronos Service - One-Click Start
echo ========================================
echo.

:: === Step 1: Verify WSL2 Debian is running ===
echo [1/4] Checking WSL2 Debian status...
wsl -d Debian -- echo "WSL2 Debian is running" >nul 2>&1
if %errorlevel% neq 0 (
    echo        WSL2 Debian not running, starting...
    wsl -d Debian -- echo "OK" >nul 2>&1
    timeout /t 3 /nobreak >nul
)
echo        WSL2 Debian ready.
echo.

:: === Step 2: Kill existing Kronos service ===
echo [2/4] Stopping existing Kronos service...
wsl -d Debian -- bash -c "pkill -f 'kronos_service' 2>/dev/null; rm -f /tmp/kronos_service.pid"
echo        Old process cleaned.
echo.

:: === Step 3: Start Kronos service ===
echo [3/4] Starting Kronos Prediction Service...
echo        Model: NeoQuasar/Kronos-small (default, base also available via UI)
echo        Device: CUDA (RTX 4060)
echo        This may take 30-60 seconds (first time loads model into GPU)...
echo.

wsl -d Debian -- bash /mnt/f/WissenQuant/scripts/start_kronos_svc.sh

if %errorlevel% neq 0 (
    echo.
    echo [91m========================================
    echo   FAILED! Kronos service did not start.
    echo   Check logs in WSL2:  tail -50 /tmp/kronos_service.log
    echo ========================================
    echo.
    pause
    exit /b 1
)

echo.

:: === Step 4: Health check ===
echo [4/4] Health check...
timeout /t 2 /nobreak >nul
curl -s http://localhost:8101/health 2>nul
if %errorlevel% neq 0 (
    timeout /t 3 /nobreak >nul
    curl -s http://localhost:8101/health 2>nul
)
echo.

echo.
echo ========================================
echo   Kronos Service Running!
echo   Health:    http://localhost:8101/health
echo   API Docs:  http://localhost:8101/docs
echo ========================================
echo.
echo Kronos is ready for prediction. Start WissenQuant frontend to use it.
echo.

timeout /t 5 /nobreak >nul