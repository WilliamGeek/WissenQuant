"""自选股管理 API (基于用户数据库 + a-stock-data 行情)

所有接口均需要用户认证，数据按用户隔离。
"""

import json
import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel, Field
from fastapi.concurrency import run_in_threadpool

from app.bridge.stock_data_adapter import StockDataAdapter
from app.db.user_db import (
    get_user_watchlist, add_to_watchlist, remove_from_watchlist,
    batch_add_to_watchlist, batch_remove_from_watchlist,
    update_watchlist_item, reorder_watchlist, move_watchlist_item,
)
from app.api.auth_deps import require_auth

logger = logging.getLogger(__name__)
router = APIRouter()


# ──────────────────────────────────────────────────────────
# Pydantic 模型
# ─────────────────────────────────────────────────────────

class WatchlistAddRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6, description="股票代码")
    name: str = Field(default="", description="股票名称（留空则自动获取）")
    remark: str = Field(default="", description="备注")
    alert_price: Dict[str, float] = Field(default={}, description="价格提醒 {type: price}")


class WatchlistBatchAddRequest(BaseModel):
    codes: List[str] = Field(..., description="股票代码列表")


class WatchlistUpdateRequest(BaseModel):
    remark: Optional[str] = Field(default=None, description="备注")
    alert_price: Optional[Dict[str, float]] = Field(default=None, description="价格提醒")
    name: Optional[str] = Field(default=None, description="股票名称")


class WatchlistReorderRequest(BaseModel):
    """批量排序请求"""
    orders: List[Dict[str, Any]] = Field(..., description="[{code, sort_order}, ...]")


# ──────────────────────────────────────────────────────────
# Helper: 获取用户自选股 + 实时行情
# ────────────────────────────────────────────────────────

def _get_user_watchlist_with_quotes(user_id: int) -> List[Dict[str, Any]]:
    """获取用户自选股列表并附加实时行情"""
    rows = get_user_watchlist(user_id)
    if not rows:
        return []

    codes = [row["code"] for row in rows]
    quotes_map = {}
    try:
        quotes = StockDataAdapter.get_realtime_quote(codes)
        for q in quotes:
            quotes_map[q["code"]] = q
    except Exception as e:
        logger.warning(f"获取自选股行情失败: {e}")

    result = []
    for row in rows:
        item = {
            "code": row["code"],
            "name": row["name"],
            "sort_order": row["sort_order"],
            "remark": row["remark"],
            "alert_price": json.loads(row["alert_price"]) if row["alert_price"] else {},
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        # 附加行情
        q = quotes_map.get(row["code"], {})
        if q:
            item["price"] = q.get("price", 0)
            item["change_pct"] = q.get("change_pct", 0)
            item["change"] = q.get("change", 0)
            item["volume"] = q.get("volume", 0)
            item["turnover"] = q.get("turnover", 0)
            item["pe"] = q.get("pe")
            item["pb"] = q.get("pb")
            item["market_cap"] = q.get("market_cap")
        result.append(item)
    return result


# ──────────────────────────────────────────────────────────
# API 端点
# ─────────────────────────────────────────────────────────

@router.get("/list")
async def get_watchlist(user: dict = Depends(require_auth)):
    """获取用户自选股列表（含实时行情）"""
    try:
        result = await run_in_threadpool(_get_user_watchlist_with_quotes, user["id"])
        return {"code": 0, "msg": "success", "data": result}
    except Exception as e:
        logger.error(f"获取自选股列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add")
async def add_stock(req: WatchlistAddRequest, user: dict = Depends(require_auth)):
    """添加自选股"""
    code = req.code.strip()
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")

    # 获取股票名称（如果未提供）
    name = req.name.strip() if req.name.strip() else ""
    if not name:
        try:
            quotes = await run_in_threadpool(StockDataAdapter.get_realtime_quote, [code])
            name = quotes[0].get("name", code) if quotes else code
        except Exception:
            name = code

    result = await run_in_threadpool(add_to_watchlist, user["id"], code, name, req.remark)
    if not result:
        raise HTTPException(status_code=400, detail="该股票已在自选股中")
    return {"code": 0, "msg": "添加成功", "data": {"code": code, "name": name}}


@router.post("/add-batch")
async def add_batch(req: WatchlistBatchAddRequest, user: dict = Depends(require_auth)):
    """批量添加自选股"""
    valid_codes = [c.strip() for c in req.codes if c.strip().isdigit() and len(c.strip()) == 6]
    if not valid_codes:
        raise HTTPException(status_code=400, detail="没有有效的股票代码")

    # 批量获取行情名称
    try:
        quotes_list = await run_in_threadpool(StockDataAdapter.get_realtime_quote, valid_codes)
        name_map = {q["code"]: q.get("name", q["code"]) for q in quotes_list}
    except Exception:
        name_map = {}

    stocks = [{"code": c, "name": name_map.get(c, c), "remark": ""} for c in valid_codes]
    result = await run_in_threadpool(batch_add_to_watchlist, user["id"], stocks)
    return {"code": 0, "msg": f"成功添加 {result['added']} 只股票", "data": result}


@router.delete("/remove/{code}")
async def remove_stock(code: str, user: dict = Depends(require_auth)):
    """移除自选股"""
    code = code.strip()
    result = await run_in_threadpool(remove_from_watchlist, user["id"], code)
    if not result:
        raise HTTPException(status_code=404, detail="未找到该股票")
    return {"code": 0, "msg": "已移除", "data": {"code": code}}


@router.post("/remove-batch")
async def remove_batch(req: WatchlistBatchAddRequest, user: dict = Depends(require_auth)):
    """批量移除自选股"""
    valid_codes = [c.strip() for c in req.codes if c.strip()]
    if not valid_codes:
        raise HTTPException(status_code=400, detail="没有有效的股票代码")
    count = await run_in_threadpool(batch_remove_from_watchlist, user["id"], valid_codes)
    return {"code": 0, "msg": f"已移除 {count} 只股票", "data": {"removed": count}}


@router.put("/update/{code}")
async def update_stock(code: str, req: WatchlistUpdateRequest, user: dict = Depends(require_auth)):
    """更新自选股信息"""
    code = code.strip()
    updates = {}
    if req.remark is not None:
        updates["remark"] = req.remark
    if req.alert_price is not None:
        updates["alert_price"] = json.dumps(req.alert_price, ensure_ascii=False)
    if req.name is not None:
        updates["name"] = req.name

    if not updates:
        raise HTTPException(status_code=400, detail="没有需要更新的字段")

    result = await run_in_threadpool(update_watchlist_item, user["id"], code, updates)
    if not result:
        raise HTTPException(status_code=404, detail="未找到该股票")
    return {"code": 0, "msg": "更新成功"}


@router.post("/reorder")
async def reorder_watchlist_api(req: WatchlistReorderRequest, user: dict = Depends(require_auth)):
    """批量重排自选股顺序"""
    result = await run_in_threadpool(reorder_watchlist, user["id"], req.orders)
    return {"code": 0, "msg": "排序已更新" if result else "排序失败"}


@router.post("/move/{code}/{direction}")
async def move_stock(code: str, direction: str, user: dict = Depends(require_auth)):
    """上移/下移单只股票"""
    if direction not in ("up", "down"):
        raise HTTPException(status_code=400, detail="direction 必须是 up 或 down")
    result = await run_in_threadpool(move_watchlist_item, user["id"], code.strip(), direction)
    if not result:
        raise HTTPException(status_code=400, detail="移动失败（可能已在边界）")
    return {"code": 0, "msg": "移动成功"}
