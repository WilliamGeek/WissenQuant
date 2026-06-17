# ============================================================
# WissenQuant Windows 环境一键安装脚本
# 功能: 安装Python后端依赖 + Node.js前端依赖
# 用法: powershell -ExecutionPolicy Bypass -File install_windows.ps1
# ============================================================

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  WissenQuant Windows 环境安装" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: 检查 Python ──
Write-Host "[1/5] Checking Python..." -ForegroundColor Yellow
try {
    $pyVer = python --version 2>&1
    Write-Host "       $pyVer" -ForegroundColor Green
} catch {
    Write-Host "       ERROR: Python not found. Please install Python 3.9+" -ForegroundColor Red
    exit 1
}

# ── Step 2: 安装后端Python依赖 ──
Write-Host "[2/5] Installing backend Python dependencies..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\backend"
try {
    pip install -r requirements.txt
    Write-Host "       Backend deps installed." -ForegroundColor Green
} catch {
    Write-Host "       WARNING: Some deps may have failed. Continuing..." -ForegroundColor Yellow
}
Pop-Location

# ── Step 3: 检查 Node.js ──
Write-Host "[3/5] Checking Node.js..." -ForegroundColor Yellow
try {
    $nodeVer = node --version 2>&1
    Write-Host "       Node $nodeVer" -ForegroundColor Green
} catch {
    Write-Host "       ERROR: Node.js not found. Please install Node.js 18+" -ForegroundColor Red
    exit 1
}

# ── Step 4: 安装前端npm依赖 ──
Write-Host "[4/5] Installing frontend npm dependencies..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\frontend"
try {
    npm install
    Write-Host "       Frontend deps installed." -ForegroundColor Green
} catch {
    Write-Host "       ERROR: npm install failed." -ForegroundColor Red
    Pop-Location
    exit 1
}
Pop-Location

# ── Step 5: 配置 .env ──
Write-Host "[5/5] Configuring environment..." -ForegroundColor Yellow
$envFile = "$ProjectRoot\backend\.env"
if (-not (Test-Path $envFile)) {
    Copy-Item "$ProjectRoot\backend\.env.example" $envFile -ErrorAction SilentlyContinue
    Write-Host "       Created .env from .env.example - PLEASE EDIT with your API keys" -ForegroundColor Yellow
} else {
    Write-Host "       .env already exists, skipping." -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Windows environment ready!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Edit backend\.env with your AI API keys" -ForegroundColor White
Write-Host "  2. Run WSL setup: wsl bash install_wsl.sh" -ForegroundColor White
Write-Host "  3. Start backend:  .\start_backend.ps1" -ForegroundColor White
Write-Host "  4. Start frontend: .\start_frontend.ps1" -ForegroundColor White
Write-Host "  5. Start Kronos:   .\start_kronos.bat" -ForegroundColor White
Write-Host ""