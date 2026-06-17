"""增强因子 API 路由

提供基本面、资金面、情绪面因子数据接口。
"""

import logging
from fastapi import APIRouter, Query
from typing import Optional, List

from app.services.enhanced_factors import enhanced_factor_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/fundamental/{code}")
async def get_fundamental_factors_api(code: str):
    """获取个股基本面因子

    返回: ROE, ROA, 毛利率, 净利率, 资产负债率, 营收增长率, 净利润增长率, PE, PB, PEG
    """
    try:
        result = enhanced_factor_service.get_fundamental_factors(code)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"基本面因子接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {}}


@router.get("/fund-flow/{code}")
async def get_fund_flow_factors_api(code: str, days: int = Query(default=120)):
    """获取个股资金面因子

    返回: 5日/20日/120日主力净流入, 主力净流入占比, 超大单/大单净流入占比
    """
    try:
        result = enhanced_factor_service.get_fund_flow_factors(code, days)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"资金面因子接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {}}


@router.get("/sentiment/{code}")
async def get_sentiment_factors_api(code: str):
    """获取个股情绪面因子

    返回: 融资余额变化率, 分析师评级, EPS预期差
    """
    try:
        result = enhanced_factor_service.get_sentiment_factors(code)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"情绪面因子接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {}}


@router.get("/all/{code}")
async def get_all_factors_api(code: str):
    """获取个股全部增强因子

    返回: 基本面 + 资金面 + 情绪面 综合因子
    """
    try:
        result = enhanced_factor_service.get_all_factors(code)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"综合因子接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {}}


@router.post("/batch")
async def get_batch_factors_api(codes: List[str]):
    """批量获取多只股票的增强因子

    Args:
        codes: 股票代码列表

    Returns:
        DataFrame 格式的因子数据
    """
    try:
        df = enhanced_factor_service.preprocess_factors_for_training(codes)
        if df is None:
            return {"code": 0, "msg": "无数据", "data": []}
        return {"code": 0, "msg": "success", "data": df.to_dict("records"), "cached": False}
    except Exception as e:
        logger.error(f"批量因子接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}
