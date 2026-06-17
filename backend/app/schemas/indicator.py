"""技术指标相关 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Optional, Dict


class IndicatorCalculateRequest(BaseModel):
    """指标计算请求"""
    code: str = Field(..., min_length=6, max_length=6, description="股票代码")
    indicator: str = Field(..., description="指标名称: macd/rsi/boll/kdj/ma/volume")
    days: int = Field(default=120, ge=10, le=1000, description="计算天数")
    params: Optional[Dict[str, float]] = Field(default=None, description="指标参数")


class IndicatorResultResponse(BaseModel):
    """指标计算结果"""
    dates: list
    values: list
    name: str