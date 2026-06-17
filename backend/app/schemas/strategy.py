"""策略相关 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Optional


class StrategyGenerateRequest(BaseModel):
    """AI策略生成请求"""
    description: str = Field(..., min_length=5, max_length=2000, description="策略描述")
    platform: str = Field(default="python", pattern="^(python|javascript)$", description="目标平台")
    style: Optional[str] = Field(default=None, description="策略风格")


class StrategyGenerateResponse(BaseModel):
    """AI策略生成响应"""
    code: str = Field(..., description="生成的策略代码")
    explanation: str = Field(..., description="策略说明")
    platform: str = Field(..., description="代码平台")


class StrategyListItem(BaseModel):
    """策略列表项"""
    id: str
    description: str
    platform: str
    created_at: str