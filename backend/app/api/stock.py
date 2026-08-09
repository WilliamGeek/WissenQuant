"""股票数据 API 路由 (基于 a-stock-data 直连)"""

import logging
import math
import hashlib
from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.schemas.stock import KlineItem, RealtimeQuoteResponse, NorthboundFlowItem, StockSearchItem
from app.services.stock_service import stock_service
from app.services.eltdx_service import eltdx_service

logger = logging.getLogger(__name__)
router = APIRouter()

# 筹码分布缓存：key = (code, days, adjust, end_date) -> result
_chip_cache: dict = {}
_CHIP_CACHE_TTL = 300  # 5 分钟缓存


@router.get("/{code}/kline", response_model=list[KlineItem])
async def get_kline(
    code: str,
    days: int = Query(default=365, ge=1, le=2000, description="获取天数"),
    adjust: str = Query(default="none", pattern="^(none|qfq|hfq)$", description="复权类型: none=不复权, qfq=前复权, hfq=后复权"),
    period: str = Query(default="daily", pattern="^(daily|weekly|monthly)$", description="K线周期: daily=日K, weekly=周K, monthly=月K"),
):
    """获取K线数据"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")
    
    # 尝试使用 eltdx 获取多周期K线
    try:
        period_map = {"daily": "day", "weekly": "week", "monthly": "month"}
        tdx_period = period_map.get(period, "day")
        data = eltdx_service.get_kline(code, days, tdx_period, adjust)
        if data:
            return data
    except Exception as e:
        logger.warning(f"eltdx 获取K线失败，降级到 stock_service: {e}")
    
    # 降级到原有数据源（仅支持日K）
    if period != "daily":
        raise HTTPException(status_code=400, detail="当前数据源仅支持日K线")
    
    return stock_service.get_kline(code, days, adjust=adjust)


@router.get("/{code}/minutes")
async def get_minutes(code: str):
    """获取当日分时数据"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")
    
    data = eltdx_service.get_today_minutes(code)
    if not data:
        raise HTTPException(status_code=404, detail="分时数据不可用")
    
    return data


@router.get("/{code}/auction")
async def get_auction(code: str):
    """获取集合竞价数据"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")

    data = eltdx_service.get_auction_data(code)
    if not data:
        raise HTTPException(status_code=404, detail="集合竞价数据不可用")

    return data


@router.get("/{code}/history-minutes")
async def get_history_minutes(
    code: str,
    date: str = Query(..., description="交易日期，格式 YYYY-MM-DD"),
):
    """获取历史分时数据"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")

    data = eltdx_service.get_history_minutes(code, date)
    if not data:
        raise HTTPException(status_code=404, detail="该日分时数据不可用")

    return data


@router.get("/{code}/quote", response_model=RealtimeQuoteResponse)
async def get_realtime_quote(code: str):
    """获取实时行情"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")
    # 使用 run_in_threadpool 避免阻塞事件循环
    result = await run_in_threadpool(stock_service.get_quote, code)
    if result is None:
        raise HTTPException(status_code=404, detail="未找到该股票行情")
    return result


@router.get("/search", response_model=list[StockSearchItem])
async def search_stock(keyword: str = Query(..., min_length=1, description="搜索关键词")):
    """搜索股票"""
    return stock_service.search(keyword)


@router.get("/northbound", response_model=list[NorthboundFlowItem])
async def get_northbound_flow(
    days: int = Query(default=30, ge=1, le=365, description="获取天数"),
):
    """获取北向资金流向"""
    return stock_service.get_northbound_flow(days)


# ──────────────────────────────────────────────────────────
# 筹码分布（基于量价分布算法）
# ──────────────────────────────────────────────────────────

def _calc_chip_distribution(kline_data: list, bins: int = 60) -> dict:
    """基于历史K线量价分布计算筹码分布

    算法：将每个交易日的成交量按价格区间分布，近期数据权重更高（时间衰减）
    """
    if not kline_data or len(kline_data) < 10:
        return {"price_levels": [], "avg_cost": 0, "concentration": 0, "profit_ratio": 0, "current_price": 0}

    # 提取价格范围
    prices = []
    for d in kline_data:
        prices.extend([d["low"], d["high"]])
    min_price = min(prices)
    max_price = max(prices)

    if max_price <= min_price:
        return {"price_levels": [], "avg_cost": 0, "concentration": 0, "profit_ratio": 0, "current_price": 0}

    # 创建价格区间
    price_step = (max_price - min_price) / bins
    chip_distribution = [0.0] * bins

    total_days = len(kline_data)
    decay_factor = 0.98  # 时间衰减因子

    for i, day in enumerate(kline_data):
        # 时间权重：越近的数据权重越高
        time_weight = decay_factor ** (total_days - 1 - i)

        low = day["low"]
        high = day["high"]
        volume = day["volume"]
        close = day["close"]

        # 计算该日价格覆盖的区间
        low_bin = max(0, int((low - min_price) / price_step))
        high_bin = min(bins - 1, int((high - min_price) / price_step))

        if high_bin <= low_bin:
            # 价格波动很小，集中在一个区间
            bin_idx = low_bin
            chip_distribution[bin_idx] += volume * time_weight
        else:
            # 按价格区间均匀分布成交量
            for bin_idx in range(low_bin, high_bin + 1):
                bin_low = min_price + bin_idx * price_step
                bin_high = bin_low + price_step
                # 计算该区间与当日价格范围的重叠比例
                overlap_low = max(low, bin_low)
                overlap_high = min(high, bin_high)
                if overlap_high > overlap_low:
                    overlap_ratio = (overlap_high - overlap_low) / (high - low)
                    chip_distribution[bin_idx] += volume * time_weight * overlap_ratio

    # 归一化
    total_chips = sum(chip_distribution)
    if total_chips > 0:
        chip_distribution = [c / total_chips * 100 for c in chip_distribution]

    # 构建价格层级数据
    price_levels = []
    for i in range(bins):
        price = round(min_price + (i + 0.5) * price_step, 2)
        ratio = round(chip_distribution[i], 2)
        if ratio > 0.1:  # 只显示占比>0.1%的层级
            price_levels.append({"price": price, "ratio": ratio})

    # 计算关键指标
    current_price = kline_data[-1]["close"]

    # 平均成本（加权平均）
    total_weighted = sum(
        (min_price + (i + 0.5) * price_step) * chip_distribution[i]
        for i in range(bins)
    )
    avg_cost = round(total_weighted / 100, 2) if total_chips > 0 else 0

    # 筹码集中度：90%筹码集中的价格区间宽度 / 当前价格
    sorted_chips = sorted(
        [(min_price + (i + 0.5) * price_step, chip_distribution[i]) for i in range(bins)],
        key=lambda x: x[0]
    )
    cumulative = 0
    start_price = 0
    end_price = 0
    for price, ratio in sorted_chips:
        if cumulative < 5:
            start_price = price
        cumulative += ratio
        if cumulative >= 95:
            end_price = price
            break
    concentration = round((end_price - start_price) / current_price * 100, 2) if current_price > 0 else 0

    # 获利比例：当前价格以上的筹码占比
    profit_chips = sum(
        chip_distribution[i]
        for i in range(bins)
        if (min_price + (i + 0.5) * price_step) < current_price
    )
    profit_ratio = round(profit_chips, 2)

    return {
        "price_levels": price_levels,
        "avg_cost": avg_cost,
        "concentration": concentration,
        "profit_ratio": profit_ratio,
        "current_price": current_price,
        "min_price": round(min_price, 2),
        "max_price": round(max_price, 2),
    }


@router.get("/{code}/chip-distribution")
async def get_chip_distribution(
    code: str,
    days: int = Query(default=365, ge=30, le=2000, description="计算天数"),
    adjust: str = Query(default="qfq", pattern="^(none|qfq|hfq)$", description="复权类型"),
    end_date: str = Query(default=None, description="截止日期，格式 YYYY-MM-DD，不传则使用最新数据"),
):
    """获取筹码分布数据，支持按截止日期计算历史筹码分布"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")

    try:
        # 缓存键
        cache_key = f"{code}:{days}:{adjust}:{end_date or ''}"
        if cache_key in _chip_cache:
            return {"code": 0, "msg": "success", "data": _chip_cache[cache_key]}

        kline_data = stock_service.get_kline(code, days, adjust=adjust)
        if not kline_data:
            return {"code": 0, "msg": "无K线数据", "data": None}

        # 按截止日期截断K线数据
        if end_date:
            kline_data = [d for d in kline_data if d["date"] <= end_date]
            if not kline_data:
                return {"code": 0, "msg": "该日期无K线数据", "data": None}

        result = _calc_chip_distribution(kline_data)

        # 写入缓存
        _chip_cache[cache_key] = result
        # 限制缓存大小
        if len(_chip_cache) > 100:
            oldest_key = next(iter(_chip_cache))
            del _chip_cache[oldest_key]

        return {"code": 0, "msg": "success", "data": result}
    except Exception as e:
        logger.error(f"筹码分布计算异常: {e}")
        return {"code": -1, "msg": "筹码分布计算失败，请稍后重试", "data": None}