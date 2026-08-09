"""Kronos 预测服务 API 路由 (代理至 WSL2 Kronos 服务)"""

import logging
import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from app.core.config import settings
from app.services.stock_service import stock_service
from app.schemas.stock import KlineItem

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Schema ──
class KlineDataPoint(BaseModel):
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float = 0.0


class KronosPredictRequest(BaseModel):
    klines: List[KlineDataPoint] = Field(..., min_length=10, max_length=512)
    pred_len: int = Field(default=60, ge=1, le=200)
    temperature: float = Field(default=1.0, ge=0.1, le=5.0, alias="T")
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    sample_count: int = Field(default=1, ge=1, le=5)
    freq: str = Field(default="D")


class KronosPredictResponse(BaseModel):
    success: bool
    predictions: Optional[List[Dict[str, Any]]] = None
    lookback: int
    pred_len: int
    inference_time_ms: float
    vram_used_mb: Optional[float] = None
    error: Optional[str] = None


class KronosHealthResponse(BaseModel):
    status: str
    model: str
    device: str
    vram_used_mb: Optional[float] = None
    vram_total_mb: Optional[float] = None


class KronosModelInfoResponse(BaseModel):
    available_models: Dict[str, str]
    current_model: Optional[str]
    loading: bool


class KronosModelSwitchRequest(BaseModel):
    model_key: str = Field(..., description="模型标识: small 或 base")


class KronosModelSwitchResponse(BaseModel):
    success: bool
    model: str
    error: Optional[str] = None


class StockPredictRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6, description="6位股票代码")
    days: int = Field(default=365, ge=10, le=2000, description="历史数据天数")
    pred_len: int = Field(default=30, ge=1, le=120, description="预测长度")
    temperature: float = Field(default=1.0, ge=0.1, le=5.0, alias="T")
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    freq: str = Field(default="daily", description="daily/weekly/monthly")
    adjust: str = Field(default="none", description="复权类型: none(不复权)/qfq(前复权)/hfq(后复权)")


def _kline_to_kronos(klines: List[Dict[str, Any]]) -> List[Dict[str, float]]:
    """将 stock_data_adapter 返回的K线转换为 Kronos 格式"""
    return [
        {
            "open": k["open"],
            "high": k["high"],
            "low": k["low"],
            "close": k["close"],
            "volume": k.get("volume", 0),
            "amount": k.get("amount", k.get("volume", 0) * k["close"]),
        }
        for k in klines
    ]


# ── Helper ──
async def _proxy_kronos(endpoint: str, method: str = "GET", json_data: dict = None):
    """代理请求到 WSL2 Kronos 服务"""
    url = f"{settings.KRONOS_SERVICE_URL}{endpoint}"
    try:
        async with httpx.AsyncClient(timeout=settings.KRONOS_TIMEOUT) as client:
            if method == "GET":
                resp = await client.get(url)
            else:
                resp = await client.post(url, json=json_data)
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError:
        logger.error(f"无法连接到 Kronos 服务: {url}")
        raise HTTPException(
            status_code=503,
            detail=f"Kronos服务未启动 ({settings.KRONOS_SERVICE_URL})，"
                   f"请在WSL2中运行 start_kronos_svc.sh"
        )
    except httpx.HTTPStatusError as e:
        logger.error(f"Kronos服务返回错误: {e.response.status_code}")
        raise HTTPException(status_code=502, detail=f"Kronos服务错误: {e}")
    except Exception as e:
        logger.error(f"代理请求异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Routes ──
@router.get("/health", response_model=KronosHealthResponse)
async def kronos_health():
    """Kronos 服务健康检查"""
    data = await _proxy_kronos("/health")
    return KronosHealthResponse(**data)


@router.get("/models/info", response_model=KronosModelInfoResponse)
async def kronos_model_info():
    """获取可用模型信息"""
    data = await _proxy_kronos("/models/info")
    return KronosModelInfoResponse(**data)


@router.post("/models/switch", response_model=KronosModelSwitchResponse)
async def kronos_model_switch(request: KronosModelSwitchRequest):
    """切换模型"""
    payload = request.model_dump()
    data = await _proxy_kronos("/models/switch", method="POST", json_data=payload)
    return KronosModelSwitchResponse(**data)


@router.post("/predict", response_model=KronosPredictResponse)
async def kronos_predict(request: KronosPredictRequest):
    """Kronos K线预测"""
    payload = request.model_dump(by_alias=True)
    data = await _proxy_kronos("/predict", method="POST", json_data=payload)
    return KronosPredictResponse(**data)


@router.post("/predict/batch")
async def kronos_predict_batch(requests: List[KronosPredictRequest]):
    """Kronos 批量预测"""
    payload = [r.model_dump(by_alias=True) for r in requests]
    data = await _proxy_kronos("/predict/batch", method="POST", json_data=payload)
    return data


# ═══ 股票数据集成端点 ═══

@router.get("/kline/{code}/compare", response_model=Dict[str, Any])
async def kronos_compare_adjust(
    code: str,
    days: int = Query(default=30, ge=10, le=365),
):
    """诊断端点：对比不同复权方式的价格差异

    同时获取 none(不复权)、qfq(前复权)、hfq(后复权)三种数据，
    返回最近N天的收盘价对比，用于验证复权是否生效。
    """
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码，需6位数字")

    results = {}
    for adjust_type in ["none", "qfq", "hfq"]:
        klines = await run_in_threadpool(stock_service.get_kline, code, days, adjust_type)
        results[adjust_type] = [
            {"date": k["date"], "close": round(k["close"], 2)}
            for k in klines
        ] if klines else []

    # 计算差异摘要
    summary = {}
    if results["none"] and results["qfq"]:
        common_dates = [
            (n["close"], q["close"])
            for n, q in zip(results["none"], results["qfq"])
            if n["date"] == q["date"]
        ]
        if common_dates:
            diffs = [abs(n - q) for n, q in common_dates]
            summary["qfq_vs_none"] = {
                "max_diff": round(max(diffs), 2),
                "avg_diff": round(sum(diffs) / len(diffs), 2),
                "same_count": sum(1 for d in diffs if d < 0.001),
                "diff_count": sum(1 for d in diffs if d >= 0.001),
            }

    if results["none"] and results["hfq"]:
        common_dates = [
            (n["close"], h["close"])
            for n, h in zip(results["none"], results["hfq"])
            if n["date"] == h["date"]
        ]
        if common_dates:
            diffs = [abs(n - h) for n, h in common_dates]
            summary["hfq_vs_none"] = {
                "max_diff": round(max(diffs), 2),
                "avg_diff": round(sum(diffs) / len(diffs), 2),
                "same_count": sum(1 for d in diffs if d < 0.001),
                "diff_count": sum(1 for d in diffs if d >= 0.001),
            }

    return {
        "code": code,
        "days": days,
        "data": results,
        "summary": summary,
        "diagnosis": (
            "复权数据差异正常" if summary.get("qfq_vs_none", {}).get("diff_count", 0) > 0
            else "复权与不复权数据完全一致，复权功能可能未生效，请检查 mootdx 版本"
        ),
    }


@router.get("/kline/{code}", response_model=List[KlineItem])
async def kronos_get_kline(
    code: str,
    days: int = Query(default=365, ge=10, le=2000),
    adjust: str = Query(default="none", pattern="^(none|qfq|hfq)$", description="复权类型: none/qfq/hfq"),
):
    """获取股票K线数据（含amount成交额，适配Kronos模型）"""
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码，需6位数字")
    klines = await run_in_threadpool(stock_service.get_kline, code, days, adjust)
    if not klines:
        raise HTTPException(status_code=404, detail=f"未找到 {code} 的K线数据")
    return klines


@router.post("/predict/stock/{code}", response_model=KronosPredictResponse)
async def kronos_predict_stock(
    code: str,
    days: int = Query(default=365, ge=10, le=2000),
    pred_len: int = Query(default=30, ge=1, le=120),
    temperature: float = Query(default=1.0, ge=0.1, le=5.0, alias="T"),
    top_p: float = Query(default=0.9, ge=0.0, le=1.0),
    sample_count: int = Query(default=1, ge=1, le=5),
    freq: str = Query(default="daily"),
    adjust: str = Query(default="none", pattern="^(none|qfq|hfq)$", description="复权类型"),
):
    """一键预测：拉取真实股票K线 → Kronos预测

    流程:
    1. 通过 a-stock-data (mootdx) 拉取指定股票的K线数据
    2. 转换为 Kronos 模型格式
    3. 发送到 WSL2 Kronos 服务进行推理
    4. 返回预测结果
    """
    if not code.isdigit() or len(code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码，需6位数字")

    # 1. 拉取K线数据
    logger.info(f"拉取 {code} 的K线数据 (days={days}, freq={freq}, adjust={adjust})")
    klines = await run_in_threadpool(stock_service.get_kline, code, days, adjust)

    if not klines:
        raise HTTPException(status_code=404, detail=f"未找到 {code} 的K线数据")

    logger.info(f"获取到 {len(klines)} 条K线数据: {klines[0]['date']} ~ {klines[-1]['date']}")

    # 2. 限制最大输入长度
    max_input = 512
    if len(klines) > max_input:
        klines = klines[-max_input:]
        logger.info(f"截取最近 {max_input} 条K线")

    # 3. 转换为 Kronos 格式
    kronos_klines = _kline_to_kronos(klines)

    # 4. 代理到 Kronos 服务
    freq_map = {"daily": "D", "weekly": "W", "monthly": "M"}
    payload = {
        "klines": kronos_klines,
        "pred_len": pred_len,
        "T": temperature,
        "top_p": top_p,
        "sample_count": sample_count,
        "freq": freq_map.get(freq, "D"),
    }

    logger.info(f"发送预测请求: {len(kronos_klines)}条K线 → 预测{pred_len}期")
    data = await _proxy_kronos("/predict", method="POST", json_data=payload)
    return KronosPredictResponse(**data)