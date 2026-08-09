"""因子查询相关 Pydantic Schema"""

from pydantic import BaseModel
from typing import List, Optional


class FactorInfo(BaseModel):
    """因子信息"""
    name: str
    description: str = ""
    category: str = "其他"
    formula: str = ""


class FactorListResponse(BaseModel):
    """因子列表响应"""
    total: int
    factors: List[FactorInfo]