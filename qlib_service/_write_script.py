#!/usr/bin/env python3
"""Generate start_qlib_wsl.ps1 with proper UTF-8 encoding (no BOM)"""
import os

script = r'''[CmdletBinding()]
param(
    [string]$Distribution = "Debian",
    [int]$Port = 8100,
    [switch]$Install,
    [switch]$Stop,
    [switch]$Status
)

$ErrorActionPreference = "Stop"

function Write-Success {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Green
}

function Write-ErrorMsg {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Red
}

function Write-Info {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Cyan
}

function Write-Warn {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Yellow
}

function Test-WSL {
    try {
        $null = wsl --version 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Test-Distro {
    param([string]$Distro)
    $distros = wsl -l -q 2>$null
    return ($distros -contains $Distro)
}

function Test-ServiceRunning {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$Port/health" -TimeoutSec 2 -UseBasicParsing 2>$null
        return ($response.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Stop-QlibService {
    Write-Info "Stopping WSL2 qlib service..."
    wsl -d $Distribution -- bash -c "pkill -f 'python3 main.py' 2>/dev/null || true"
    Start-Sleep -Seconds 1
    Write-Success "Service stopped"
}

function Get-QlibStatus {
    Write-Info "Checking qlib service status..."
    if (Test-ServiceRunning) {
        Write-Success "qlib service is running (port $Port)"
        try {
            $response = Invoke-RestMethod -Uri "http://localhost:$Port/health" -TimeoutSec 2
            Write-Info "  Qlib initialized: $($response.qlib_initialized)"
        } catch [System.Exception] {
            $null = $_
        }
        return $true
    } else {
        Write-Warn "qlib service is not running"
        return $false
    }
}

function Install-QlibDependencies {
    Write-Info "Installing dependencies in WSL2..."
    wsl -d $Distribution -- bash -c "cd /mnt/f/WissenQuant/qlib_service && bash setup.sh"
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Dependencies installed"
    } else {
        Write-ErrorMsg "Dependency installation failed"
        exit 1
    }
}

function Start-QlibService {
    Write-Info "Starting WSL2 qlib service..."
    if (Test-ServiceRunning) {
        Write-Warn "Service already running, stopping..."
        Stop-QlibService
        Start-Sleep -Seconds 1
    }
    $bashCmd = "cd /mnt/f/WissenQuant/qlib_service && source `$HOME/qlib_svc_venv/bin/activate && export QLIB_SERVICE_PORT=$Port && nohup python3 main.py > `$HOME/qlib_service.log 2>&1 &"
    wsl -d $Distribution -- bash -c $bashCmd
    if ($LASTEXITCODE -ne 0) {
        Write-ErrorMsg "Service start failed"
        exit 1
    }
    Write-Info "Waiting for service..."
    $maxWait = 15
    $waited = 0
    while ($waited -lt $maxWait) {
        Start-Sleep -Seconds 1
        $waited++
        if (Test-ServiceRunning) {
            Write-Success "qlib service started successfully!"
            Write-Info "  URL: http://localhost:$Port"
            Write-Info "  Health: http://localhost:$Port/health"
            Write-Info "  API Docs: http://localhost:$Port/docs"
            return
        }
        if ($waited % 3 -eq 0) {
            Write-Info "  Waiting... ($waited/$maxWait s)"
        }
    }
    Write-Warn "Service may have failed, checking logs:"
    wsl -d $Distribution -- bash -c "tail -20 `$HOME/qlib_service.log"
    exit 1
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  WISSENQUANT - Qlib WSL2 Service" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-WSL)) {
    Write-ErrorMsg "WSL2 is not installed"
    Write-Info "Run: wsl --install"
    exit 1
}

if (-not (Test-Distro $Distribution)) {
    Write-ErrorMsg "Distribution '$Distribution' not found"
    Write-Info "Available distributions:"
    wsl -l -q
    exit 1
}

if ($Stop) {
    Stop-QlibService
    exit 0
}

if ($Status) {
    Get-QlibStatus
    exit 0
}

if ($Install) {
    Install-QlibDependencies
    exit 0
}

Write-Info "WSL2 environment OK"
Start-QlibService
'''

output_path = os.path.join(os.path.dirname(__file__), 'start_qlib_wsl.ps1')
with open(output_path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(script)

print(f"Script written to: {output_path}")
print(f"File size: {os.path.getsize(output_path)} bytes")
