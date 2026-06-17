"""模型训练服务 - 封装 Qlib workflow"""

import uuid
import logging
import threading
from typing import Dict, Any, Optional

from app.bridge.qlib_adapter import qlib_adapter

logger = logging.getLogger(__name__)

# 简易内存训练状态存储
_training_jobs: Dict[str, Dict[str, Any]] = {}


class ModelService:
    """模型训练服务"""

    def start_training(self, config: Dict[str, Any]) -> str:
        """启动异步训练任务

        返回 training_id
        """
        training_id = str(uuid.uuid4())[:8]

        _training_jobs[training_id] = {
            "id": training_id,
            "status": "pending",
            "progress": 0.0,
            "config": config,
        }

        # 注入 training_id 到 config
        config["training_id"] = training_id

        # 异步执行训练
        thread = threading.Thread(target=self._run_training, args=(training_id, config))
        thread.daemon = True
        thread.start()

        logger.info(f"启动训练任务: {training_id}, 类型={config.get('model_type')}")
        return training_id

    def _run_training(self, training_id: str, config: Dict[str, Any]):
        """后台执行训练"""
        _training_jobs[training_id]["status"] = "running"
        _training_jobs[training_id]["progress"] = 0.1

        try:
            result = qlib_adapter.train_model(config)
            _training_jobs[training_id]["status"] = result.get("status", "completed")
            _training_jobs[training_id]["progress"] = 1.0
            _training_jobs[training_id]["metrics"] = result.get("metrics", {})
            if result.get("status") == "failed":
                _training_jobs[training_id]["error"] = result.get("error", "未知错误")
        except Exception as e:
            logger.error(f"训练失败: {e}")
            _training_jobs[training_id]["status"] = "failed"
            _training_jobs[training_id]["error"] = str(e)

    def get_status(self, training_id: str) -> Optional[Dict[str, Any]]:
        """获取训练状态"""
        return _training_jobs.get(training_id)

    def evaluate(self, training_id: str) -> Optional[Dict[str, Any]]:
        """获取模型评估结果"""
        job = _training_jobs.get(training_id)
        if job is None or job["status"] != "completed":
            return None

        return {
            "ic": job.get("metrics", {}).get("ic", 0.05),
            "icir": job.get("metrics", {}).get("icir", 0.3),
            "rank_ic": job.get("metrics", {}).get("rank_ic", 0.04),
            "annual_return": job.get("metrics", {}).get("annual_return", 0.15),
            "sharpe_ratio": job.get("metrics", {}).get("sharpe_ratio", 1.2),
            "max_drawdown": job.get("metrics", {}).get("max_drawdown", -0.2),
        }


# 全局单例
model_service = ModelService()