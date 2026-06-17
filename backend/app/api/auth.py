"""用户认证 API"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from typing import Optional

from app.db.user_db import (
    register_user, authenticate_user,
    get_user_ai_config, save_user_ai_config,
    get_user_watchlist, add_to_watchlist, remove_from_watchlist,
    add_strategy_history, get_strategy_history,
    add_backtest_history, get_backtest_history,
    save_kronos_prediction, get_kronos_prediction,
)
from app.api.auth_deps import (
    create_session, remove_session, require_auth, get_user_from_token,
)

logger = logging.getLogger(__name__)
router = APIRouter()

# 兼容别名
_create_session = create_session


# ──────────────────────────────────────────────────────────
# Pydantic 模型
# ─────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)


class AIConfigRequest(BaseModel):
    base_url: str
    api_key: str
    model: str


class WatchlistAddRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)
    name: str = Field(default="")
    remark: str = Field(default="")


class StrategyHistoryRequest(BaseModel):
    platform: str
    description: str
    code: str


class BacktestHistoryRequest(BaseModel):
    stock_code: str
    start_date: str
    end_date: str
    strategy_desc: str = ""
    model_type: Optional[str] = None
    metrics: dict = {}
    equity_curve: list = []
    trades: list = []


class KronosPredictionRequest(BaseModel):
    stock_code: str
    horizon: int
    prediction: dict
    ttl_hours: int = 24


@router.post("/register")
async def register(req: RegisterRequest):
    """注册用户"""
    result = register_user(req.username, req.password)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "注册失败"))
    return {"code": 0, "msg": "注册成功", "data": {"username": result["username"]}}


@router.post("/login")
async def login(req: LoginRequest):
    """用户登录"""
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = _create_session(user)
    return {"code": 0, "msg": "登录成功", "data": {"token": token, "user": user}}


@router.post("/logout")
async def logout(x_session: Optional[str] = Header(None)):
    """退出登录"""
    remove_session(x_session)
    return {"code": 0, "msg": "已退出"}


@router.get("/me")
async def get_current_user(user: dict = Depends(require_auth)):
    """获取当前用户信息"""
    return {"code": 0, "data": user}


# ──────────────────────────────────────────────────────────
# AI配置（用户隔离）
# ─────────────────────────────────────────────────────────

@router.get("/ai-config")
async def get_ai_config(user: dict = Depends(require_auth)):
    """获取用户AI配置"""
    config = get_user_ai_config(user["id"])
    if config:
        # 隐藏部分key
        key = config["api_key"]
        masked = key[:4] + "****" + key[-4:] if len(key) > 8 else "****"
        return {"code": 0, "data": {**config, "api_key": masked}}
    return {"code": 0, "data": None}


@router.put("/ai-config")
async def save_ai_config(req: AIConfigRequest, user: dict = Depends(require_auth)):
    """保存用户AI配置"""
    save_user_ai_config(user["id"], req.base_url, req.api_key, req.model)
    return {"code": 0, "msg": "配置已保存"}


# ──────────────────────────────────────────────────────────
# 自选股（用户隔离）
# ────────────────────────────────────────────────────────

@router.get("/watchlist")
async def get_watchlist(user: dict = Depends(require_auth)):
    """获取用户自选股"""
    items = get_user_watchlist(user["id"])
    return {"code": 0, "data": items}


@router.post("/watchlist")
async def add_watchlist_item(req: WatchlistAddRequest, user: dict = Depends(require_auth)):
    """添加自选股"""
    success = add_to_watchlist(user["id"], req.code, req.name, req.remark)
    if not success:
        raise HTTPException(status_code=400, detail="该股票已在自选股中")
    return {"code": 0, "msg": "已添加"}


@router.delete("/watchlist/{code}")
async def remove_watchlist_item(code: str, user: dict = Depends(require_auth)):
    """移除自选股"""
    success = remove_from_watchlist(user["id"], code)
    if not success:
        raise HTTPException(status_code=404, detail="未找到")
    return {"code": 0, "msg": "已移除"}


# ──────────────────────────────────────────────────────────
# 策略历史（用户隔离）
# ─────────────────────────────────────────────────────────

@router.get("/strategy-history")
async def get_strategies(user: dict = Depends(require_auth)):
    """获取策略历史"""
    items = get_strategy_history(user["id"])
    return {"code": 0, "data": items}


@router.post("/strategy-history")
async def add_strategy(req: StrategyHistoryRequest, user: dict = Depends(require_auth)):
    """添加策略历史"""
    sid = add_strategy_history(user["id"], req.platform, req.description, req.code)
    return {"code": 0, "data": {"id": sid}}


# ──────────────────────────────────────────────────────────
# 回测历史（用户隔离）
# ─────────────────────────────────────────────────────────

@router.get("/backtest-history")
async def get_backtests(user: dict = Depends(require_auth)):
    """获取回测历史"""
    items = get_backtest_history(user["id"])
    return {"code": 0, "data": items}


@router.post("/backtest-history")
async def add_backtest(req: BacktestHistoryRequest, user: dict = Depends(require_auth)):
    """添加回测历史"""
    bid = add_backtest_history(user["id"], req.model_dump())
    return {"code": 0, "data": {"id": bid}}


# ──────────────────────────────────────────────────────────
# Kronos预测（用户隔离）
# ─────────────────────────────────────────────────────────

@router.get("/kronos-prediction/{stock_code}/{horizon}")
async def get_prediction(stock_code: str, horizon: int, user: dict = Depends(require_auth)):
    """获取缓存的Kronos预测"""
    pred = get_kronos_prediction(user["id"], stock_code, horizon)
    if pred:
        return {"code": 0, "data": pred, "cached": True}
    return {"code": 0, "data": None, "cached": False}


@router.post("/kronos-prediction")
async def save_prediction(req: KronosPredictionRequest, user: dict = Depends(require_auth)):
    """保存Kronos预测"""
    pid = save_kronos_prediction(user["id"], req.stock_code, req.horizon, req.prediction, req.ttl_hours)
    return {"code": 0, "data": {"id": pid}}
