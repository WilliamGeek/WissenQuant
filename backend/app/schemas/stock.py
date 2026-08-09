"""股票数据相关 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Optional, List


class KlineItem(BaseModel):
    """K线数据项"""
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    amount: Optional[float] = None


class RealtimeQuoteResponse(BaseModel):
    """实时行情"""
    code: str
    name: str = ""
    price: float
    change: float
    change_pct: float
    volume: float
    turnover: float = 0.0
    pe: Optional[float] = None
    pb: Optional[float] = None
    market_cap: Optional[float] = None


class NorthboundFlowItem(BaseModel):
    """北向资金流向"""
    date: str
    net_flow: float


class StockSearchItem(BaseModel):
    """股票搜索结果"""
    code: str
    name: str