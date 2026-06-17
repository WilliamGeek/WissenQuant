"""用户认证与数据管理数据库

存储:
- 用户表 (users): 用户名、密码hash、盐值、创建时间
- 自选股表 (watchlist): 用户隔离的自选股
- AI配置表 (ai_config): 用户API配置
- 策略历史表 (strategy_history): 回测/策略记录
- Kronos预测结果表 (kronos_predictions): 预测结果缓存
"""

import sqlite3
import hashlib
import secrets
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "wissenquant.db"


def _get_conn() -> sqlite3.Connection:
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """初始化所有数据表"""
    conn = _get_conn()
    try:
        # 用户表
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                username    TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt        TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                last_login  TEXT
            )
        """)

        # 自选股表（用户隔离）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS watchlist (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                code        TEXT NOT NULL,
                name        TEXT NOT NULL DEFAULT '',
                sort_order  INTEGER NOT NULL DEFAULT 0,
                remark      TEXT NOT NULL DEFAULT '',
                alert_price TEXT NOT NULL DEFAULT '{}',
                created_at  TEXT NOT NULL,
                updated_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, code)
            )
        """)

        # AI配置表（用户隔离）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_configs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL UNIQUE,
                base_url    TEXT NOT NULL,
                api_key     TEXT NOT NULL,
                model       TEXT NOT NULL,
                updated_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # 策略历史表（用户隔离，限制数量）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS strategy_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                platform    TEXT NOT NULL,
                description TEXT NOT NULL,
                code        TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # 回测历史表（用户隔离）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS backtest_history (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER NOT NULL,
                stock_code      TEXT NOT NULL,
                start_date      TEXT NOT NULL,
                end_date        TEXT NOT NULL,
                strategy_desc   TEXT NOT NULL DEFAULT '',
                model_type      TEXT,
                metrics         TEXT NOT NULL DEFAULT '{}',
                equity_curve    TEXT NOT NULL DEFAULT '[]',
                trades          TEXT NOT NULL DEFAULT '[]',
                created_at      TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Kronos预测结果表（用户隔离，自动清理）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kronos_predictions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                stock_code  TEXT NOT NULL,
                horizon     INTEGER NOT NULL,
                prediction  TEXT NOT NULL DEFAULT '{}',
                created_at  TEXT NOT NULL,
                expires_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # 模型仓库表（用户隔离）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_models (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                training_id TEXT NOT NULL,
                name        TEXT NOT NULL,
                model_type  TEXT NOT NULL,
                status      TEXT NOT NULL DEFAULT 'completed',
                config      TEXT NOT NULL DEFAULT '{}',
                metrics     TEXT NOT NULL DEFAULT '{}',
                model_file  TEXT NOT NULL DEFAULT '',
                stock_code  TEXT NOT NULL DEFAULT '',
                created_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, training_id)
            )
        """)

        conn.commit()

        # 创建默认管理员账户（admin/admin123）
        _create_default_user(conn)

        logger.info(f"用户数据库已初始化: {DB_PATH}")
    finally:
        conn.close()


def _hash_password(password: str, salt: str) -> str:
    """密码hash (SHA-256 + salt)"""
    return hashlib.sha256((salt + password).encode()).hexdigest()


def _create_default_user(conn: sqlite3.Connection) -> None:
    """创建默认管理员账户"""
    existing = conn.execute("SELECT id FROM users WHERE username=?", ("admin",)).fetchone()
    if existing:
        return

    salt = secrets.token_hex(16)
    password_hash = _hash_password("admin123", salt)
    conn.execute(
        "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
        ("admin", password_hash, salt, datetime.now().isoformat()),
    )
    logger.info("默认管理员账户已创建: admin")


def register_user(username: str, password: str) -> Dict[str, Any]:
    """注册新用户"""
    conn = _get_conn()
    try:
        existing = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            return {"success": False, "error": "用户名已存在"}

        salt = secrets.token_hex(16)
        password_hash = _hash_password(password, salt)
        conn.execute(
            "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, salt, datetime.now().isoformat()),
        )
        conn.commit()
        return {"success": True, "username": username}
    except Exception as e:
        logger.error(f"注册失败: {e}")
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """用户认证"""
    conn = _get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if not row:
            return None

        password_hash = _hash_password(password, row["salt"])
        if password_hash != row["password_hash"]:
            return None

        # 更新最后登录时间
        conn.execute("UPDATE users SET last_login=? WHERE id=?", (datetime.now().isoformat(), row["id"]))
        conn.commit()

        return {
            "id": row["id"],
            "username": row["username"],
            "created_at": row["created_at"],
            "last_login": row["last_login"],
        }
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# 自选股（用户隔离）
# ─────────────────────────────────────────────────────────

def get_user_watchlist(user_id: int) -> List[Dict[str, Any]]:
    """获取用户自选股"""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM watchlist WHERE user_id=? ORDER BY sort_order ASC, id ASC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_to_watchlist(user_id: int, code: str, name: str = "", remark: str = "") -> bool:
    """添加自选股"""
    conn = _get_conn()
    try:
        max_order = conn.execute(
            "SELECT MAX(sort_order) FROM watchlist WHERE user_id=?", (user_id,)
        ).fetchone()[0] or 0
        now = datetime.now().isoformat()
        conn.execute(
            """INSERT OR IGNORE INTO watchlist (user_id, code, name, sort_order, remark, alert_price, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, '{}', ?, ?)""",
            (user_id, code, name, max_order + 1, remark, now, now),
        )
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def remove_from_watchlist(user_id: int, code: str) -> bool:
    """移除自选股"""
    conn = _get_conn()
    try:
        cursor = conn.execute("DELETE FROM watchlist WHERE user_id=? AND code=?", (user_id, code))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def batch_add_to_watchlist(user_id: int, stocks: List[Dict[str, str]]) -> Dict[str, Any]:
    """批量添加自选股
    
    Args:
        user_id: 用户ID
        stocks: [{"code": "000001", "name": "平安银行", "remark": ""}, ...]
    
    Returns:
        {"added": int, "skipped": int, "failed": int}
    """
    conn = _get_conn()
    try:
        # 获取已有代码
        existing = {row["code"] for row in conn.execute(
            "SELECT code FROM watchlist WHERE user_id=?", (user_id,)
        ).fetchall()}
        
        max_order = conn.execute(
            "SELECT MAX(sort_order) FROM watchlist WHERE user_id=?", (user_id,)
        ).fetchone()[0] or 0
        
        now = datetime.now().isoformat()
        added = 0
        skipped = 0
        failed = 0
        
        for i, stock in enumerate(stocks):
            code = stock.get("code", "").strip()
            name = stock.get("name", code)
            remark = stock.get("remark", "")
            
            if code in existing:
                skipped += 1
                continue
            
            try:
                conn.execute(
                    """INSERT INTO watchlist (user_id, code, name, sort_order, remark, alert_price, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, '{}', ?, ?)""",
                    (user_id, code, name, max_order + added + 1, remark, now, now),
                )
                added += 1
            except sqlite3.IntegrityError:
                failed += 1
        
        conn.commit()
        return {"added": added, "skipped": skipped, "failed": failed}
    finally:
        conn.close()


def batch_remove_from_watchlist(user_id: int, codes: List[str]) -> int:
    """批量移除自选股"""
    conn = _get_conn()
    try:
        placeholders = ",".join("?" for _ in codes)
        cursor = conn.execute(
            f"DELETE FROM watchlist WHERE user_id=? AND code IN ({placeholders})",
            [user_id] + codes,
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def update_watchlist_item(user_id: int, code: str, updates: Dict[str, Any]) -> bool:
    """更新自选股信息
    
    Args:
        user_id: 用户ID
        code: 股票代码
        updates: {"remark": "...", "alert_price": {...}, ...}
    """
    if not updates:
        return False
    
    conn = _get_conn()
    try:
        # 确保是用户的股票
        row = conn.execute(
            "SELECT id FROM watchlist WHERE user_id=? AND code=?", (user_id, code)
        ).fetchone()
        if not row:
            return False
        
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k}=?" for k in updates.keys())
        conn.execute(
            f"UPDATE watchlist SET {set_clause} WHERE user_id=? AND code=?",
            list(updates.values()) + [user_id, code],
        )
        conn.commit()
        return True
    finally:
        conn.close()


def reorder_watchlist(user_id: int, orders: List[Dict[str, Any]]) -> bool:
    """批量重排自选股顺序
    
    Args:
        user_id: 用户ID
        orders: [{"code": "000001", "sort_order": 0}, ...]
    """
    conn = _get_conn()
    try:
        now = datetime.now().isoformat()
        for item in orders:
            code = item.get("code")
            order = item.get("sort_order", 0)
            if code:
                conn.execute(
                    "UPDATE watchlist SET sort_order=?, updated_at=? WHERE user_id=? AND code=?",
                    (order, now, user_id, code),
                )
        conn.commit()
        return True
    finally:
        conn.close()


def move_watchlist_item(user_id: int, code: str, direction: str) -> bool:
    """上移/下移单只股票
    
    Args:
        user_id: 用户ID
        code: 股票代码
        direction: "up" 或 "down"
    """
    if direction not in ("up", "down"):
        return False
    
    conn = _get_conn()
    try:
        current = conn.execute(
            "SELECT * FROM watchlist WHERE user_id=? AND code=?", (user_id, code)
        ).fetchone()
        if not current:
            return False
        
        current_order = current["sort_order"]
        
        if direction == "up":
            neighbor = conn.execute(
                "SELECT * FROM watchlist WHERE user_id=? AND sort_order < ? ORDER BY sort_order DESC LIMIT 1",
                (user_id, current_order),
            ).fetchone()
        else:
            neighbor = conn.execute(
                "SELECT * FROM watchlist WHERE user_id=? AND sort_order > ? ORDER BY sort_order ASC LIMIT 1",
                (user_id, current_order),
            ).fetchone()
        
        if neighbor:
            now = datetime.now().isoformat()
            conn.execute(
                "UPDATE watchlist SET sort_order=?, updated_at=? WHERE user_id=? AND code=?",
                (neighbor["sort_order"], now, user_id, code),
            )
            conn.execute(
                "UPDATE watchlist SET sort_order=?, updated_at=? WHERE user_id=? AND code=?",
                (current_order, now, user_id, neighbor["code"]),
            )
            conn.commit()
            return True
        return False
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# 模型仓库（用户隔离）
# ─────────────────────────────────────────────────────────

def get_user_models(user_id: int) -> List[Dict[str, Any]]:
    """获取用户所有模型"""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM user_models WHERE user_id=? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["config"] = json.loads(d["config"]) if d["config"] else {}
            d["metrics"] = json.loads(d["metrics"]) if d["metrics"] else {}
            result.append(d)
        return result
    finally:
        conn.close()


def get_user_model(user_id: int, training_id: str) -> Optional[Dict[str, Any]]:
    """获取用户单个模型"""
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM user_models WHERE user_id=? AND training_id=?",
            (user_id, training_id),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["config"] = json.loads(d["config"]) if d["config"] else {}
        d["metrics"] = json.loads(d["metrics"]) if d["metrics"] else {}
        return d
    finally:
        conn.close()


def add_user_model(user_id: int, training_id: str, name: str, model_type: str,
                   stock_code: str, config: Dict, metrics: Dict, model_file: str) -> bool:
    """添加用户模型"""
    conn = _get_conn()
    try:
        now = datetime.now().isoformat()
        conn.execute(
            """INSERT INTO user_models (user_id, training_id, name, model_type, status, config, metrics, model_file, stock_code, created_at)
               VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, ?, ?)""",
            (user_id, training_id, name, model_type,
             json.dumps(config, ensure_ascii=False),
             json.dumps(metrics, ensure_ascii=False),
             model_file, stock_code, now),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def update_user_model(user_id: int, training_id: str, updates: Dict[str, Any]) -> bool:
    """更新用户模型信息"""
    if not updates:
        return False
    conn = _get_conn()
    try:
        # 确保是用户的模型
        row = conn.execute(
            "SELECT id FROM user_models WHERE user_id=? AND training_id=?",
            (user_id, training_id),
        ).fetchone()
        if not row:
            return False

        set_clause = ", ".join(f"{k}=?" for k in updates.keys())
        values = []
        for v in updates.values():
            if isinstance(v, (dict, list)):
                values.append(json.dumps(v, ensure_ascii=False))
            else:
                values.append(v)
        conn.execute(
            f"UPDATE user_models SET {set_clause} WHERE user_id=? AND training_id=?",
            values + [user_id, training_id],
        )
        conn.commit()
        return True
    finally:
        conn.close()


def delete_user_model(user_id: int, training_id: str) -> bool:
    """删除用户模型"""
    conn = _get_conn()
    try:
        cursor = conn.execute(
            "DELETE FROM user_models WHERE user_id=? AND training_id=?",
            (user_id, training_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# AI配置（用户隔离）
# ─────────────────────────────────────────────────────────

def get_user_ai_config(user_id: int) -> Optional[Dict[str, Any]]:
    """获取用户AI配置"""
    conn = _get_conn()
    try:
        row = conn.execute("SELECT * FROM ai_configs WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_user_ai_config(user_id: int, base_url: str, api_key: str, model: str) -> bool:
    """保存用户AI配置"""
    conn = _get_conn()
    try:
        now = datetime.now().isoformat()
        conn.execute(
            """INSERT INTO ai_configs (user_id, base_url, api_key, model, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                   base_url=excluded.base_url,
                   api_key=excluded.api_key,
                   model=excluded.model,
                   updated_at=excluded.updated_at""",
            (user_id, base_url, api_key, model, now),
        )
        conn.commit()
        return True
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# 策略历史（用户隔离，限制50条）
# ─────────────────────────────────────────────────────────

def add_strategy_history(user_id: int, platform: str, description: str, code: str) -> int:
    """添加策略历史"""
    conn = _get_conn()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute(
            "INSERT INTO strategy_history (user_id, platform, description, code, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, platform, description[:200], code, now),
        )
        conn.commit()
        strategy_id = cursor.lastrowid

        # 清理旧数据（保留最近50条）
        conn.execute(
            """DELETE FROM strategy_history WHERE user_id=? AND id NOT IN (
                SELECT id FROM strategy_history WHERE user_id=? ORDER BY created_at DESC LIMIT 50
            )""",
            (user_id, user_id),
        )
        conn.commit()
        return strategy_id
    finally:
        conn.close()


def get_strategy_history(user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    """获取策略历史"""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM strategy_history WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# 回测历史（用户隔离，保留最近30天）
# ────────────────────────────────────────────────────────

def add_backtest_history(user_id: int, data: Dict[str, Any]) -> int:
    """添加回测历史"""
    conn = _get_conn()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute(
            """INSERT INTO backtest_history
               (user_id, stock_code, start_date, end_date, strategy_desc, model_type, metrics, equity_curve, trades, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                data.get("stock_code", ""),
                data.get("start_date", ""),
                data.get("end_date", ""),
                data.get("strategy_desc", ""),
                data.get("model_type"),
                json.dumps(data.get("metrics", {}), ensure_ascii=False),
                json.dumps(data.get("equity_curve", []), ensure_ascii=False),
                json.dumps(data.get("trades", []), ensure_ascii=False),
                now,
            ),
        )
        conn.commit()

        # 清理30天前的数据
        from datetime import timedelta
        cutoff = (datetime.now() - timedelta(days=30)).isoformat()
        conn.execute("DELETE FROM backtest_history WHERE user_id=? AND created_at<?", (user_id, cutoff))
        conn.commit()

        return cursor.lastrowid
    finally:
        conn.close()


def get_backtest_history(user_id: int) -> List[Dict[str, Any]]:
    """获取回测历史"""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM backtest_history WHERE user_id=? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["metrics"] = json.loads(d["metrics"]) if d["metrics"] else {}
            d["equity_curve"] = json.loads(d["equity_curve"]) if d["equity_curve"] else []
            d["trades"] = json.loads(d["trades"]) if d["trades"] else []
            result.append(d)
        return result
    finally:
        conn.close()


# ──────────────────────────────────────────────────────────
# Kronos预测（用户隔离，自动清理过期）
# ────────────────────────────────────────────────────────

def save_kronos_prediction(user_id: int, stock_code: str, horizon: int, prediction: Dict[str, Any], ttl_hours: int = 24) -> int:
    """保存Kronos预测结果"""
    conn = _get_conn()
    try:
        now = datetime.now()
        expires = (now + timedelta(hours=ttl_hours)).isoformat()
        cursor = conn.execute(
            """INSERT INTO kronos_predictions (user_id, stock_code, horizon, prediction, created_at, expires_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, stock_code, horizon, json.dumps(prediction, ensure_ascii=False), now.isoformat(), expires),
        )
        conn.commit()

        # 清理过期数据
        conn.execute("DELETE FROM kronos_predictions WHERE user_id=? AND expires_at<?", (user_id, now.isoformat()))
        conn.commit()

        return cursor.lastrowid
    finally:
        conn.close()


def get_kronos_prediction(user_id: int, stock_code: str, horizon: int) -> Optional[Dict[str, Any]]:
    """获取缓存的Kronos预测"""
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM kronos_predictions WHERE user_id=? AND stock_code=? AND horizon=? AND expires_at>?",
            (user_id, stock_code, horizon, datetime.now().isoformat()),
        ).fetchone()
        if row:
            d = dict(row)
            d["prediction"] = json.loads(d["prediction"])
            return d
        return None
    finally:
        conn.close()


# 初始化数据库
init_db()
