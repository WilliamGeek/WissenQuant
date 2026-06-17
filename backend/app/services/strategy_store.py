"""策略持久化存储服务"""

import json
import uuid
import logging
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)


class StrategyStore:
    """策略元信息存储 (JSON文件)"""

    def __init__(self):
        self.meta_file = settings.STRATEGY_DIR / "strategies_meta.json"
        self.code_dir = settings.STRATEGY_DIR
        self.code_dir.mkdir(parents=True, exist_ok=True)

    def _load_meta(self) -> List[Dict[str, Any]]:
        """加载元信息"""
        if self.meta_file.exists():
            try:
                with open(self.meta_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_meta(self, meta: List[Dict[str, Any]]):
        """保存元信息"""
        with open(self.meta_file, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    def add(self, description: str, code: str, platform: str) -> Dict[str, Any]:
        """添加策略

        返回: {id, description, platform, created_at}
        """
        strategy_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now().isoformat()

        # 保存代码文件
        ext = ".py" if platform == "python" else ".js"
        code_file = self.code_dir / f"{strategy_id}{ext}"
        with open(code_file, "w", encoding="utf-8") as f:
            f.write(code)

        # 更新元信息
        entry = {
            "id": strategy_id,
            "description": description[:100],
            "platform": platform,
            "created_at": timestamp,
        }

        meta = self._load_meta()
        meta.insert(0, entry)
        self._save_meta(meta[:50])  # 保留最近50条

        return entry

    def list_all(self) -> List[Dict[str, Any]]:
        """列出所有策略"""
        return self._load_meta()[:20]

    def get_code(self, strategy_id: str) -> str:
        """获取策略代码"""
        for ext in [".py", ".js"]:
            code_file = self.code_dir / f"{strategy_id}{ext}"
            if code_file.exists():
                return code_file.read_text(encoding="utf-8")
        return ""


# 全局单例
strategy_store = StrategyStore()