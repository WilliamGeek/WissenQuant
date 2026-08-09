"""
eltdx API 路由
提供 TDX 增强数据接口
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional
import logging

from app.services.eltdx_service import eltdx_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tdx", tags=["TDX增强数据"])


@router.get("/health")
async def health_check():
    """检查 eltdx 服务状态"""
    return eltdx_service.health_check()


@router.get("/quote/{code}")
async def get_realtime_quote(code: str):
    """
    获取单只股票实时行情
    
    Args:
        code: 股票代码（如 000001, 600000）
    
    Returns:
        行情数据
    """
    data = eltdx_service.get_realtime_quote([code])
    if not data:
        raise HTTPException(status_code=404, detail="行情数据不可用")
    return {"code": 0, "msg": "success", "data": data[0]}


@router.post("/quotes")
async def get_batch_quotes(codes: List[str]):
    """
    批量获取实时行情
    
    Args:
        codes: 股票代码列表
    
    Returns:
        行情数据列表
    """
    if len(codes) > 80:
        raise HTTPException(status_code=400, detail="单次最多查询80只股票")
    
    data = eltdx_service.get_realtime_quote(codes)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/depth/{code}")
async def get_depth(code: str):
    """
    获取五档盘口
    
    Args:
        code: 股票代码
    
    Returns:
        五档盘口数据
    """
    data = eltdx_service.get_depth([code])
    if not data:
        raise HTTPException(status_code=404, detail="盘口数据不可用")
    return {"code": 0, "msg": "success", "data": data[0]}


@router.get("/kline/{code}")
async def get_kline(
    code: str,
    count: int = 365,
    period: str = "day",
    adjust: Optional[str] = "qfq"
):
    """
    获取K线数据
    
    Args:
        code: 股票代码
        count: 数量（默认365）
        period: 周期（1min/5min/15min/30min/60min/day/week/month）
        adjust: 复权类型（qfq前复权/hfq后复权/none不复权）
    
    Returns:
        K线数据列表
    """
    if period not in ('1min', '5min', '15min', '30min', '60min', 'day', 'week', 'month'):
        raise HTTPException(status_code=400, detail="无效的K线周期")
    
    if adjust not in ('qfq', 'hfq', 'none', None):
        raise HTTPException(status_code=400, detail="无效的复权类型")
    
    data = eltdx_service.get_kline(code, count, period, adjust)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/kline/all/{code}")
async def get_all_kline(
    code: str,
    period: str = "day",
    adjust: Optional[str] = "qfq"
):
    """
    获取全部K线数据（自动分页）
    
    Args:
        code: 股票代码
        period: 周期
        adjust: 复权类型
    
    Returns:
        全部K线数据
    """
    data = eltdx_service.get_all_kline(code, period, adjust)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/minutes/{code}")
async def get_today_minutes(code: str):
    """
    获取当日分时数据
    
    Args:
        code: 股票代码
    
    Returns:
        分时数据列表
    """
    data = eltdx_service.get_today_minutes(code)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/minutes/history/{code}")
async def get_history_minutes(code: str, trading_date: str):
    """
    获取历史分时数据
    
    Args:
        code: 股票代码
        trading_date: 交易日期（YYYY-MM-DD）
    
    Returns:
        历史分时数据
    """
    data = eltdx_service.get_history_minutes(code, trading_date)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/trades/{code}")
async def get_today_trades(
    code: str,
    start: int = 0,
    count: int = 1800
):
    """
    获取当日成交明细
    
    Args:
        code: 股票代码
        start: 起始位置（分页）
        count: 获取数量（默认1800）
    
    Returns:
        成交明细列表
    """
    data = eltdx_service.get_today_trades(code, start, count)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/auction/{code}")
async def get_auction_data(code: str):
    """
    获取09:25集合竞价快照
    
    Args:
        code: 股票代码
    
    Returns:
        集合竞价数据
    """
    data = eltdx_service.get_auction_data(code)
    if not data:
        return {"code": 0, "msg": "无集合竞价数据", "data": None}
    return {"code": 0, "msg": "success", "data": data}


@router.get("/profile/{code}")
async def get_stock_profile(code: str):
    """
    获取股票基本信息
    
    Args:
        code: 股票代码
    
    Returns:
        股票基本信息
    """
    data = eltdx_service.get_stock_profile([code])
    if not data:
        raise HTTPException(status_code=404, detail="股票信息不可用")
    return {"code": 0, "msg": "success", "data": data[0]}


@router.post("/profiles")
async def get_batch_profiles(codes: List[str]):
    """
    批量获取股票基本信息
    
    Args:
        codes: 股票代码列表
    
    Returns:
        股票信息列表
    """
    if len(codes) > 80:
        raise HTTPException(status_code=400, detail="单次最多查询80只股票")
    
    data = eltdx_service.get_stock_profile(codes)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/company/{code}")
async def get_company_profile(code: str):
    """
    获取公司概况
    
    Args:
        code: 股票代码
    
    Returns:
        公司概况数据
    """
    data = eltdx_service.get_company_profile(code)
    if not data:
        return {"code": 0, "msg": "无公司概况数据", "data": None}
    return {"code": 0, "msg": "success", "data": data}


@router.get("/finance/{code}")
async def get_finance_report(
    code: str,
    report_type: str = "zcfzb"
):
    """
    获取财务报表
    
    Args:
        code: 股票代码
        report_type: 报表类型（zcfzb资产负债表/lrb利润表/xjllb现金流量表）
    
    Returns:
        财务报表数据
    """
    if report_type not in ('zcfzb', 'lrb', 'xjllb'):
        raise HTTPException(status_code=400, detail="无效的报表类型")
    
    data = eltdx_service.get_finance_report(code, report_type)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/forecast/{code}")
async def get_profit_forecast(code: str):
    """
    获取盈利预测
    
    Args:
        code: 股票代码
    
    Returns:
        盈利预测数据
    """
    data = eltdx_service.get_profit_forecast(code)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/topics/{code}")
async def get_hot_topics(code: str):
    """
    获取个股热点题材
    
    Args:
        code: 股票代码
    
    Returns:
        热点题材列表
    """
    data = eltdx_service.get_hot_topics(code)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/stock-topics/{code}")
async def get_stock_topics(code: str):
    """
    获取个股所属题材板块
    
    Args:
        code: 股票代码
    
    Returns:
        题材板块列表
    """
    data = eltdx_service.get_stock_topics(code)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/topic-stocks/{seed_code}")
async def get_topic_stocks(
    seed_code: str,
    topic_name: Optional[str] = None
):
    """
    获取题材板块成分股
    
    Args:
        seed_code: 种子股票代码
        topic_name: 题材名称（可选）
    
    Returns:
        成分股列表
    """
    data = eltdx_service.get_topic_stocks(seed_code, topic_name)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/valuation/{code}")
async def get_valuation(code: str):
    """
    获取估值数据
    
    Args:
        code: 股票代码
    
    Returns:
        估值数据
    """
    data = eltdx_service.get_valuation(code)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/full/{code}")
async def get_full_quote(code: str):
    """
    获取完整行情（行情+基本信息+题材）
    
    Args:
        code: 股票代码
    
    Returns:
        综合数据
    """
    data = eltdx_service.get_full_quote(code)
    return {"code": 0, "msg": "success", "data": data}
