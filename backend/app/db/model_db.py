"""模型元数据 SQLite 数据库管理

存储训练任务信息:
- training_id: 唯一ID
- name: 模型名称（自动生成+可重命名）
- model_type: lightgbm / gru
- status: completed / failed
- config: 训练配置 JSON
- metrics: 评估指标 JSON
- model_file: pickle 文件路径
- stock_code: 训练股票
- created_at: 创建时间
"""

import sqlite3
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

# 数据库文件路径
DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "models.db"


def _get_conn() -> sqlite3.Connection:
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    """初始化数据库表"""
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trained_models (
            training_id  TEXT PRIMARY KEY,
            name         TEXT NOT NULL,
            model_type   TEXT NOT NULL,
            status       TEXT NOT NULL DEFAULT 'completed',
            config       TEXT NOT NULL DEFAULT '{}',
            metrics      TEXT NOT NULL DEFAULT '{}',
            model_file   TEXT NOT NULL DEFAULT '',
            stock_code   TEXT NOT NULL DEFAULT '',
            created_at   TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()
    logger.info(f"模型数据库已初始化: {DB_PATH}")


def insert_model(
    training_id: str,
    model_type: str,
    config: Dict[str, Any],
    metrics: Dict[str, Any],
    model_file: str = "",
    stock_code: str = "",
) -> None:
    """插入训练完成的模型记录"""
    conn = _get_conn()
    # 自动命名
    now = datetime.now()
    auto_name = f"{model_type}_{now.strftime('%Y%m%d_%H%M%S')}"
    conn.execute(
        """INSERT OR REPLACE INTO trained_models
           (training_id, name, model_type, status, config, metrics, model_file, stock_code, created_at)
           VALUES (?, ?, ?, 'completed', ?, ?, ?, ?, ?)""",
        (
            training_id,
            auto_name,
            model_type,
            json.dumps(config, ensure_ascii=False),
            json.dumps(metrics, ensure_ascii=False),
            model_file,
            stock_code,
            now.isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    logger.info(f"模型已入库: {training_id} ({auto_name})")


def list_models() -> List[Dict[str, Any]]:
    """获取所有已完成的模型列表（按时间倒序）"""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM trained_models WHERE status='completed' ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        result.append({
            "training_id": row["training_id"],
            "name": row["name"],
            "model_type": row["model_type"],
            "status": row["status"],
            "config": json.loads(row["config"]) if row["config"] else {},
            "metrics": json.loads(row["metrics"]) if row["metrics"] else {},
            "model_file": row["model_file"],
            "stock_code": row["stock_code"],
            "created_at": row["created_at"],
        })
    return result


def get_model(training_id: str) -> Optional[Dict[str, Any]]:
    """获取单个模型详情"""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM trained_models WHERE training_id=?", (training_id,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    return {
        "training_id": row["training_id"],
        "name": row["name"],
        "model_type": row["model_type"],
        "status": row["status"],
        "config": json.loads(row["config"]) if row["config"] else {},
        "metrics": json.loads(row["metrics"]) if row["metrics"] else {},
        "model_file": row["model_file"],
        "stock_code": row["stock_code"],
        "created_at": row["created_at"],
    }


def rename_model(training_id: str, new_name: str) -> bool:
    """重命名模型"""
    conn = _get_conn()
    conn.execute(
        "UPDATE trained_models SET name=? WHERE training_id=?",
        (new_name, training_id),
    )
    affected = conn.total_changes
    conn.commit()
    conn.close()
    return affected > 0


def delete_model(training_id: str) -> Optional[str]:
    """删除模型记录（返回 model_file 路径以便删除文件）"""
    conn = _get_conn()
    row = conn.execute(
        "SELECT model_file FROM trained_models WHERE training_id=?", (training_id,)
    ).fetchone()
    if not row:
        conn.close()
        return None
    model_file = row["model_file"]
    conn.execute("DELETE FROM trained_models WHERE training_id=?", (training_id,))
    conn.commit()
    conn.close()
    # 删除 pickle 文件
    if model_file and Path(model_file).exists():
        Path(model_file).unlink()
        logger.info(f"模型文件已删除: {model_file}")
    return model_file


# 应用启动时自动初始化
init_db()