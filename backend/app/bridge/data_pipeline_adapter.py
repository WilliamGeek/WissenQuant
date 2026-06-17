"""数据管道适配器 - 封装 Qlib 数据下载与预处理流程

调用 data_pipeline.py 下载全A股数据并转换为 Qlib 二进制格式。
"""

import logging
import subprocess
import sys
from pathlib import Path
from typing import Optional, Dict, Any

from app.core.config import settings

logger = logging.getLogger(__name__)


class DataPipelineAdapter:
    """数据管道适配器 - 管理数据下载/更新/导出流程"""

    PIPELINE_SCRIPT = Path(settings.QLIB_WORK_DIR) / "data_pipeline.py"

    @classmethod
    def download_all_stocks(cls, start_date: str = "2010-01-01", end_date: Optional[str] = None) -> Dict[str, Any]:
        """下载全A股历史数据并导出 Qlib 格式

        参数:
            start_date: 数据起始日期
            end_date: 数据截止日期 (默认今天)

        返回:
            {success, message, ...}
        """
        if not cls.PIPELINE_SCRIPT.exists():
            return {
                "success": False,
                "message": f"data_pipeline.py 不存在: {cls.PIPELINE_SCRIPT}",
            }

        try:
            python_exe = Path(settings.PYTHON_ENV) / "Scripts" / "python.exe"

            cmd = [
                str(python_exe),
                str(cls.PIPELINE_SCRIPT),
                "--start", start_date,
            ]
            if end_date:
                cmd.extend(["--end", end_date])

            logger.info(f"执行数据管道: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600,  # 1小时超时
                cwd=str(settings.QLIB_WORK_DIR),
            )

            if result.returncode == 0:
                return {"success": True, "message": "数据下载完成", "output": result.stdout[-500:]}
            else:
                return {"success": False, "message": result.stderr[-500:] or "数据管道执行失败"}
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "数据下载超时 (超过1小时)"}
        except FileNotFoundError:
            return {"success": False, "message": f"Python 环境不存在: {settings.PYTHON_ENV}"}
        except Exception as e:
            logger.error(f"数据管道异常: {e}")
            return {"success": False, "message": str(e)}

    @classmethod
    def update_daily(cls) -> Dict[str, Any]:
        """增量更新每日数据"""
        # 下载最近3天的数据，data_pipeline 会自动去重
        import datetime
        start = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
        return cls.download_all_stocks(start_date=start)


# 全局单例
data_pipeline_adapter = DataPipelineAdapter()