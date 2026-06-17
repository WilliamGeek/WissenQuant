"""技术指标 API 路由"""

import logging
from fastapi import APIRouter, HTTPException

from app.schemas.indicator import IndicatorCalculateRequest, IndicatorResultResponse
from app.services.indicator_service import indicator_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/calculate", response_model=IndicatorResultResponse)
async def calculate_indicator(req: IndicatorCalculateRequest):
    """计算技术指标"""
    if not req.code.isdigit() or len(req.code) != 6:
        raise HTTPException(status_code=400, detail="无效的股票代码")

    try:
        result = indicator_service.calculate(
            code=req.code,
            indicator=req.indicator,
            days=req.days,
            params=req.params,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/list")
async def get_indicator_list():
    """获取可用指标列表"""
    return indicator_service.list_all()