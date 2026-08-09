@echo off
chcp 65001 >nul
echo ========================================
echo   WissenQuant One-Click Start
echo ========================================
echo.

:: Kill existing processes on port 8000 and 5173 (Windows native services)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173') do taskkill /F /PID %%a >nul 2>&1
timeout /t 1 /nobreak >nul

:: ============================================
:: Pre-check: WSL2
:: ============================================
echo Checking WSL2 availability...
wsl -d Debian -- echo "OK" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] WSL2 Debian is not running.
    echo Attempting to start WSL2...
    wsl -d Debian -- echo "OK" >nul 2>&1
    if %errorlevel% neq 0 (
        echo [ERROR] Cannot start WSL2 Debian.
        echo.
        echo Qlib and Kronos services will be skipped.
        echo Data fetching, backtesting, and AI prediction
        echo will NOT be available.
        echo.
        goto skip_wsl_services
    )
    echo WSL2 started successfully.
)
echo WSL2 Debian is ready.
echo.

:: ============================================
:: Step 1: Start Qlib Data Service (WSL2)
:: ============================================
echo [1/4] Starting Qlib Data Service (WSL2)...
echo       Provides stock data fetching and backtesting.
start "WissenQuant-Qlib" powershell -NoExit -ExecutionPolicy Bypass -File "F:\WissenQuant\qlib_service\start_qlib_wsl.ps1"
echo       Qlib: http://localhost:8100
echo.

:: ============================================
:: Step 2: Start Kronos Prediction Service (WSL2)
:: ============================================
echo [2/4] Starting Kronos Prediction Service (WSL2)...
echo       Provides AI stock price prediction (NeoQuasar/Kronos-small).
start "WissenQuant-Kronos" cmd /k "cd /d F:\WissenQuant && start_kronos.bat"
echo       Kronos: http://localhost:8101
echo.

:: ============================================
:: Wait for Qlib to be ready (max 90 seconds)
:: ============================================
echo Waiting for Qlib data service (timeout: 90s)...
echo If this takes too long, check the Qlib PowerShell window for errors.
set /a WAIT_SEC=0

:wait_qlib
timeout /t 3 /nobreak >nul
set /a WAIT_SEC+=3
curl -s http://localhost:8100/health >nul 2>&1
if not errorlevel 1 goto qlib_ready
if %WAIT_SEC% geq 90 goto qlib_timeout
echo   Waiting... (%WAIT_SEC%s)
goto wait_qlib

:qlib_timeout
echo.
echo ========================================
echo   [WARNING] Qlib did not respond in 90s.
echo.
echo   Stock data and backtesting may not
echo   work. Check the Qlib PowerShell window
echo   for error details.
echo.
echo   Common issues:
echo   - Run setup.sh in WSL2 first
echo   - Check: wsl -d Debian
echo   - Check: cat /tmp/qlib_service.log
echo ========================================
echo.
goto after_qlib_wait

:qlib_ready
echo   Qlib service is ready!
echo.

:after_qlib_wait
goto start_backend

:skip_wsl_services
echo.
echo ========================================
echo   Skipping WSL2-dependent services
echo   (Qlib + Kronos)
echo ========================================
echo.

:start_backend

:: ============================================
:: Step 3: Start Backend (FastAPI)
:: ============================================
echo [3/4] Starting Backend (FastAPI)...
start "WissenQuant-Backend" cmd /k "cd /d F:\WissenQuant\backend && F:\uv\envs\WissenQuant\Scripts\python.exe main.py"
echo       Backend: http://127.0.0.1:8000
echo.

timeout /t 3 /nobreak >nul

:: ============================================
:: Step 4: Start Frontend (Vite)
:: ============================================
echo [4/4] Starting Frontend (Vite)...
start "WissenQuant-Frontend" cmd /k "cd /d F:\WissenQuant\frontend && npm run dev"
echo       Frontend: http://localhost:5173
echo.

echo ========================================
echo   Startup Complete!
echo.
echo   Qlib:     http://localhost:8100
echo   Kronos:   http://localhost:8101
echo   Backend:  http://127.0.0.1:8000
echo   Frontend: http://localhost:5173
echo ========================================
echo.

timeout /t 3 /nobreak >nul
start http://localhost:5173