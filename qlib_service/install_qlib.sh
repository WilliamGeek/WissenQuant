#!/bin/bash
# qlib C extension installation script for WSL2
# Run inside tmux to avoid session interruption

set -e
exec > /tmp/qlib_install.log 2>&1

echo "=== Step 1: Upgrade pip ==="
source ~/qlib_svc_venv/bin/activate
pip install --upgrade pip -q

echo "=== Step 2: Install dependencies ==="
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
    pydantic-settings \
    mlflow-skinny \
    python-redis-lock \
    gym matplotlib pymongo nbconvert

echo "=== Dependencies installed ==="

echo "=== Step 3: Install qlib from source (compile C extensions) ==="
QLIB_SRC="/mnt/d/VS Code Creation/qlib"
pip install "$QLIB_SRC" --no-deps
echo "=== qlib installed ==="

echo "=== Step 4: Remove wrong qlib package ==="
pip uninstall -y qlib 2>/dev/null || true

echo "=== Step 5: Verify qlib ==="
python3 -c "
import qlib
from qlib.config import REG_CN
print('qlib version:', qlib.__version__)
from qlib.data._libs import rolling
print('C extension rolling.so loaded successfully')
print('QLIB READY')
"

echo "=== DONE ==="
