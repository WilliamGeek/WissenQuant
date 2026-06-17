"""沙箱安全执行工具

提供策略代码的安全执行环境，限制危险操作。
"""

import logging
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

# Python 危险函数/模块黑名单
FORBIDDEN_IMPORTS = [
    "os.system", "subprocess", "shutil.rmtree", "eval(", "exec(",
    "__import__", "open(", "socket", "requests",
]


def is_code_safe(code: str) -> tuple[bool, str]:
    """检查策略代码是否包含危险操作

    返回: (是否安全, 错误信息)
    """
    for forbidden in FORBIDDEN_IMPORTS:
        if forbidden in code:
            return False, f"代码包含不安全操作: {forbidden}"
    return True, ""


def execute_in_sandbox(code: str, timeout: int = 30) -> dict:
    """在沙箱中执行策略代码

    返回: {success, stdout, stderr}
    """
    safety, err = is_code_safe(code)
    if not safety:
        return {"success": False, "stdout": "", "stderr": err}

    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=True, encoding="utf-8"
        ) as f:
            f.write(code)
            f.flush()

            result = subprocess.run(
                ["python", f.name],
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout[-5000:],
                "stderr": result.stderr[-5000:],
            }
    except subprocess.TimeoutExpired:
        return {"success": False, "stdout": "", "stderr": f"代码执行超时 ({timeout}秒)"}
    except Exception as e:
        return {"success": False, "stdout": "", "stderr": str(e)}