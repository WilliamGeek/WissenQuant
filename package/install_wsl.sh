#!/bin/bash
# ============================================================
# WissenQuant WSL2 环境一键安装脚本
# 功能: 创建Python虚拟环境 + 安装Kronos依赖 + 提取模型
# 用法: wsl bash install_wsl.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_WSL="/home/debian/Projects/wissenquant"
KRONOS_DIR="/home/debian/Projects/kronos"
VENV_DIR="$PROJECT_WSL/venv"

echo "========================================"
echo "  WissenQuant WSL2 环境安装"
echo "========================================"
echo ""

# ── Step 1: 创建项目目录 ──
echo "[1/8] Creating project directories..."
mkdir -p "$PROJECT_WSL"/{data,logs,models/kronos,scripts}
mkdir -p "$KRONOS_DIR"
echo "       Directories created."

# ── Step 2: 提取Kronos模型 ──
echo "[2/8] Extracting Kronos models..."
if [ -f "$SCRIPT_DIR/kronos-models.tar.gz" ]; then
    tar -xzf "$SCRIPT_DIR/kronos-models.tar.gz" -C "$PROJECT_WSL/models/kronos/"
    echo "       Models extracted to $PROJECT_WSL/models/kronos/"
    echo "         kronos-small: $PROJECT_WSL/models/kronos/kronos-small/"
    echo "         kronos-tokenizer-base: $PROJECT_WSL/models/kronos/kronos-tokenizer-base/"
else
    echo "       WARNING: kronos-models.tar.gz not found!"
    echo "       Models must be downloaded from HuggingFace:"
    echo "         NeoQuasar/Kronos-small"
    echo "         NeoQuasar/Kronos-Tokenizer-base"
fi

# ── Step 3: 提取Kronos源码 ──
echo "[3/8] Extracting Kronos source code..."
if [ -f "$SCRIPT_DIR/kronos-source.tar.gz" ]; then
    tar -xzf "$SCRIPT_DIR/kronos-source.tar.gz" -C "$KRONOS_DIR/"
    echo "       Kronos source extracted to $KRONOS_DIR/"
else
    echo "       WARNING: kronos-source.tar.gz not found!"
fi

# ── Step 4: 复制Windows端脚本到WSL ──
echo "[4/8] Copying bridge scripts..."
if [ -f "$SCRIPT_DIR/qlib_service" ]; then
    # qlib_service is on Windows side, already in source zip
    echo "       Scripts accessible via /mnt/f/WissenQuant/"
fi

# ── Step 5: 创建Python虚拟环境 ──
echo "[5/8] Creating Python virtual environment..."
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
    echo "       Virtual environment created at $VENV_DIR"
else
    echo "       Virtual environment already exists."
fi

# ── Step 6: 安装Python依赖 ──
echo "[6/8] Installing Python dependencies..."
source "$VENV_DIR/bin/activate"
pip install --upgrade pip

# 安装Kronos核心依赖
echo "       Installing Kronos core dependencies..."
pip install numpy pandas torch

# 安装Kronos服务依赖
echo "       Installing Kronos service dependencies..."
pip install fastapi uvicorn pydantic httpx

# 安装Kronos源码依赖
if [ -f "$KRONOS_DIR/requirements.txt" ]; then
    echo "       Installing Kronos project dependencies..."
    pip install -r "$KRONOS_DIR/requirements.txt"
fi

echo "       Python dependencies installed."

# ── Step 7: 复制Kronos服务脚本 ──
echo "[7/8] Setting up Kronos service script..."
# The kronos_service.py is already in /mnt/f/WissenQuant/scripts/
# Create a local copy in WSL
if [ -f "/mnt/f/WissenQuant/scripts/kronos_service.py" ]; then
    cp /mnt/f/WissenQuant/scripts/kronos_service.py "$PROJECT_WSL/scripts/kronos_service.py"
    echo "       Service script copied."
else
    echo "       WARNING: kronos_service.py not found in Windows project."
fi

# ── Step 8: 验证安装 ──
echo "[8/8] Verifying installation..."
echo ""
echo "  Python: $(python3 --version)"
echo "  PyTorch: $(python3 -c 'import torch; print(torch.__version__)' 2>/dev/null || echo 'not installed')"
echo "  CUDA available: $(python3 -c 'import torch; print(torch.cuda.is_available())' 2>/dev/null || echo 'unknown')"
echo ""
echo "  Models:"
ls -la "$PROJECT_WSL/models/kronos/" 2>/dev/null || echo "    (not found)"
echo ""
echo "  Kronos source:"
ls "$KRONOS_DIR/model/"*.py 2>/dev/null || echo "    (not found)"

echo ""
echo "========================================"
echo "  WSL2 environment ready!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. Start Kronos service (from Windows):"
echo "     start_kronos.bat"
echo "  2. Or start manually in WSL:"
echo "     source $VENV_DIR/bin/activate"
echo "     cd $PROJECT_WSL/scripts"
echo "     python3 kronos_service.py"
echo ""