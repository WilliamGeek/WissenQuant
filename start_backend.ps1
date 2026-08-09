# WissenQuant - 后端启动脚本
# 用法: .\start_backend.ps1

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ScriptDir "backend"

Write-Host "=== WissenQuant 后端启动 ===" -ForegroundColor Cyan
Write-Host "工作目录: $BackendDir" -ForegroundColor Gray

# Python 环境
$PythonExe = "F:\uv\envs\WissenQuant\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Error "Python 解释器未找到: $PythonExe"
    exit 1
}

Write-Host "Python: $PythonExe" -ForegroundColor Gray

# 检查关键依赖
& $PythonExe -c "import dotenv, scipy, lightgbm; print('核心依赖检查通过')" 2>&1 | Write-Host

# 启动 FastAPI
Set-Location $BackendDir
Write-Host "启动 FastAPI 服务 (http://127.0.0.1:8000) ..." -ForegroundColor Green
Write-Host "API 文档: http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host ""

& $PythonExe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload