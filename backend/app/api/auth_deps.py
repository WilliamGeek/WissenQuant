"""统一认证模块 - Session管理与认证依赖

提供全局复用的Session管理和认证依赖，避免循环导入。
Session 持久化到文件，后端重启后不丢失。
"""

import json
import logging
import secrets
import sys
import time
from pathlib import Path
from typing import Optional, Dict
from fastapi import Header, HTTPException

logger = logging.getLogger(__name__)

# Session 持久化文件路径
_SESSION_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "sessions.json"
# Session 过期时间（7天）
_SESSION_EXPIRY = 7 * 24 * 3600
# 文件权限（仅所有者可读写）
_FILE_MODE = 0o600

# 跨平台文件锁
if sys.platform == "win32":
    import msvcrt
    def _lock_file(f):
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        except OSError:
            pass
    def _unlock_file(f):
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
else:
    import fcntl
    def _lock_file(f):
        fcntl.flock(f, fcntl.LOCK_EX)
    def _unlock_file(f):
        fcntl.flock(f, fcntl.LOCK_UN)


def _load_sessions() -> Dict[str, Dict]:
    """从文件加载 Session，自动清理过期 Session"""
    if _SESSION_FILE.exists():
        try:
            with open(_SESSION_FILE, "r") as f:
                _lock_file(f)
                sessions = json.load(f)
                _unlock_file(f)
            # 清理过期 Session
            now = time.time()
            cleaned = {
                k: v for k, v in sessions.items()
                if (now - v.get("_created_at", 0)) < _SESSION_EXPIRY
            }
            if len(cleaned) != len(sessions):
                logger.info(f"清理了 {len(sessions) - len(cleaned)} 个过期 Session")
                _save_sessions(cleaned)
            return cleaned
        except Exception as e:
            logger.warning(f"加载 Session 文件失败: {e}")
    return {}


def _save_sessions(sessions: Dict[str, Dict]) -> None:
    """保存 Session 到文件（带文件锁防并发冲突）"""
    _SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(_SESSION_FILE, "w") as f:
            _lock_file(f)
            json.dump(sessions, f)
            f.flush()
            _unlock_file(f)
        # 设置文件权限
        try:
            _SESSION_FILE.chmod(_FILE_MODE)
        except OSError:
            pass  # Windows 下 chmod 可能不支持
    except Exception as e:
        logger.error(f"保存 Session 文件失败: {e}")


# 内存中的 Session 缓存（启动时从文件加载）
_active_sessions: Dict[str, Dict] = _load_sessions()


def create_session(user: Dict) -> str:
    """创建用户Session（带过期时间）"""
    token = secrets.token_hex(32)
    user_with_meta = {**user, "_created_at": time.time()}
    _active_sessions[token] = user_with_meta
    _save_sessions(_active_sessions)
    return token


def get_user_from_token(token: Optional[str]) -> Optional[Dict]:
    """从token获取用户信息（检查过期）"""
    if not token:
        return None
    session = _active_sessions.get(token)
    if not session:
        return None
    # 检查是否过期
    if (time.time() - session.get("_created_at", 0)) >= _SESSION_EXPIRY:
        remove_session(token)
        return None
    return session


def remove_session(token: Optional[str]) -> None:
    """销毁Session"""
    if token and token in _active_sessions:
        del _active_sessions[token]
        _save_sessions(_active_sessions)


def require_auth(x_session: Optional[str] = Header(None)) -> Dict:
    """认证依赖 - 用于FastAPI路由"""
    user = get_user_from_token(x_session)
    if not user:
        raise HTTPException(status_code=401, detail="未登录或会话已过期")
    return user
