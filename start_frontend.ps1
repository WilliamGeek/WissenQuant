# WissenQuant - 前端启动脚本
# 用法: .\start_frontend.ps1

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $ScriptDir "frontend"

Write-Host "=== WissenQuant 前端启动 ===" -ForegroundColor Cyan
Write-Host "工作目录: $FrontendDir" -ForegroundColor Gray

# 检查 Node.js
$nodeVersion = node --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Error "Node.js 未找到，请先安装 Node.js >= 18"
    exit 1
}
Write-Host "Node.js: $nodeVersion" -ForegroundColor Gray

Set-Location $FrontendDir

# 检查依赖
if (-not (Test-Path "node_modules")) {
    Write-Host "检测到 node_modules 未安装，正在安装依赖..." -ForegroundColor Yellow
    npm install --prefer-offline
    if ($LASTEXITCODE -ne 0) {
        Write-Error "依赖安装失败"
        exit 1
    }
}

# 启动 Vite 开发服务器
Write-Host "启动 Vite 开发服务器 (http://localhost:5173) ..." -ForegroundColor Green
Write-Host "后端 API: http://127.0.0.1:8000" -ForegroundColor Green
Write-Host ""

npm run dev