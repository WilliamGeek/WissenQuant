@echo off
chcp 65001 >nul
echo ========================================
echo   WissenQuant One-Click Stop
echo ========================================
echo.

:: Kill processes on port 8000 (backend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    taskkill /F /PID %%a >nul 2>&1
)

:: Kill processes on port 5173 (frontend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173') do (
    taskkill /F /PID %%a >nul 2>&1
)

:: Kill any lingering node processes related to the project
taskkill /F /IM node.exe >nul 2>&1

:: Kill any lingering python processes related to the project
taskkill /F /FI "WINDOWTITLE eq WissenQuant-Backend" >nul 2>&1

echo ========================================
echo   All services stopped successfully!
echo ========================================
echo.
pause
