"""因子查询 API 路由"""

import logging
from fastapi import APIRouter

from app.schemas.factor import FactorListResponse, FactorInfo
from app.services.factor_service import factor_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/list", response_model=FactorListResponse)
async def get_factor_list():
    """获取可用因子列表"""
    factors = factor_service.list_all()
    return FactorListResponse(
        total=len(factors),
        factors=[FactorInfo(**f) for f in factors],
    )


@router.get("/list/names")
async def get_factor_names():
    """获取因子名称列表（仅名称，用于下拉选择）"""
    factors = factor_service.list_all()
    return {"total": len(factors), "names": [f["name"] for f in factors]}