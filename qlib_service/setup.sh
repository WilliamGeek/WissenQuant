#!/bin/bash
# Qlib Microservice - WSL2 安装脚本（完整 C 扩展版）
# 用法: bash setup.sh
# 说明: 在 WSL2 Debian 中安装 qlib 并编译 C 扩展，需要外网下载依赖

set -e

echo "========================================"
echo "  Qlib Service - WSL2 Setup"
echo "========================================"

# ── 1. 系统依赖 ──
echo ""
echo "[1/6] 检查系统依赖..."
sudo apt-get update -qq > /dev/null 2>&1
sudo apt-get install -y -qq python3 python3-pip python3-venv build-essential > /dev/null 2>&1
echo "  ✅ 系统依赖安装完成"

# ── 2. 创建虚拟环境 ──
VENV_DIR="$HOME/qlib_svc_venv"
if [ -d "$VENV_DIR" ]; then
    echo "[2/6] 虚拟环境已存在，跳过创建"
else
    echo "[2/6] 创建虚拟环境: $VENV_DIR"
    python3 -m venv "$VENV_DIR"
    echo "  ✅ 虚拟环境创建完成"
fi

source "$VENV_DIR/bin/activate"

# ── 3. 安装 qlib 依赖（最小集，跳过可选重型依赖） ──
echo "[3/6] 安装 qlib 依赖..."
pip install --upgrade pip -q

# qlib 核心依赖
pip install -q \
    numpy pandas scipy \
    scikit-learn lightgbm \
    pyyaml redis filelock loguru \
    tqdm pyarrow dill fire \
    ruamel.yaml \
    cvxpy \
    setuptools_scm \
    requests \
    fastapi uvicorn "pydantic>=2.0" \
    pydantic-settings

echo "  ✅ qlib 依赖安装完成"

# ── 4. 从源码安装 qlib（编译 C 扩展） ──
echo "[4/6] 安装 qlib（编译 C 扩展，约需 1-3 分钟）..."
QLIB_SRC="/mnt/d/VS Code Creation/qlib"
if [ -d "$QLIB_SRC/qlib" ]; then
    pip install "$QLIB_SRC" --no-deps
    echo "  ✅ qlib 安装完成"
else
    echo "  ⚠  qlib 源码目录不存在: $QLIB_SRC"
    exit 1
fi

# 清理错误的 qlib 包（PyPI 上的 qlib 是第三方包）
pip uninstall -y qlib 2>/dev/null || true

# ── 5. 验证 qlib ──
echo "[5/6] 验证 qlib..."
python3 -c "
import qlib
from qlib.config import REG_CN
print('  qlib 版本:', qlib.__version__)

# 验证 C 扩展
try:
    from qlib.data._libs import rolling
    print('  ✅ C 扩展 (_libs.rolling) 加载成功')
except ImportError as e:
    print('  ⚠  C 扩展加载失败:', e)

print('  ✅ qlib 验证通过')
" || {
    echo "  ⚠  qlib 验证失败，请检查"
    exit 1
}

# ── 6. 配置服务 ──
echo "[6/6] 配置服务..."

SERVICE_DIR="$HOME/qlib_service"
mkdir -p "$SERVICE_DIR"

# 创建符号链接到 WissenQuant 项目
WISSENQUANT_SERVICE="/mnt/f/WissenQuant/qlib_service"
if [ -f "$WISSENQUANT_SERVICE/main.py" ]; then
    ln -sf "$WISSENQUANT_SERVICE" "$SERVICE_DIR"
    echo "  ✅ 服务代码已链接: $WISSENQUANT_SERVICE"
else
    echo "  ⚠  服务代码不存在: $WISSENQUANT_SERVICE/main.py"
fi

# 创建启动脚本
cat > "$SERVICE_DIR/start.sh" << 'SCRIPT'
#!/bin/bash
cd "$(dirname "$0")"
source "$HOME/qlib_svc_venv/bin/activate"
export QLIB_SERVICE_PORT=8100
export QLIB_DATA_DIR="/mnt/d/VS Code Creation/qlib/qlib/work/data/qlib_bin"
echo "启动 Qlib 服务，端口: $QLIB_SERVICE_PORT"
python3 main.py
SCRIPT
chmod +x "$SERVICE_DIR/start.sh"

DATA_DIR="/mnt/d/VS Code Creation/qlib/qlib/work/data/qlib_bin"
if [ -d "$DATA_DIR" ]; then
    STOCK_COUNT=$(ls "$DATA_DIR/features" 2>/dev/null | wc -l)
    echo "  ✅ qlib 数据目录: $DATA_DIR ($STOCK_COUNT 只股票)"
fi

echo ""
echo "========================================"
echo "  安装完成!"
echo "========================================"
echo ""
echo "启动服务:  bash $SERVICE_DIR/start.sh"
echo "测试接口:  curl http://localhost:8100/health"
echo ""
echo "Windows 侧访问:  http://localhost:8100"
echo "  (WSL2 端口自动转发到 Windows)"
