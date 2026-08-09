@echo off
chcp 65001 >nul
echo =============================================
echo  WissenQuant 开发环境启动
echo =============================================

echo 启动后端服务 (FastAPI)...
start "WissenQuant-Backend" cmd /c "cd /d F:\WissenQuant\backend && call F:\uv\envs\WissenQuant\Scripts\activate.bat && uvicorn main:app --host 127.0.0.1 --port 8000 --reload"

echo 等待后端启动...
timeout /t 3 /nobreak >nul

echo 启动前端开发服务器 (Vite)...
start "WissenQuant-Frontend" cmd /c "cd /d F:\WissenQuant\frontend && npm run dev"

echo.
echo =============================================
echo  启动完成！
echo  前端: http://localhost:5173
echo  后端: http://127.0.0.1:8000
echo  API文档: http://127.0.0.1:8000/docs
echo =============================================
pause