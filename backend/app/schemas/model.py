"""模型训练相关 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict


class ModelTrainRequest(BaseModel):
    """模型训练请求"""
    model_type: str = Field(
        ...,
        pattern="^(lightgbm|xgboost|catboost|linear|doubleensemble|mlp|lstm|gru|transformer|tcn|tcts|hist|igmtf|krnn|sandwich|add|adarnn)$",
        description="模型类型",
    )
    train_start: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    train_end: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    valid_start: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    valid_end: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    factors: Optional[List[str]] = Field(default=None, description="因子列表")
    params: Optional[Dict] = Field(default=None, description="模型超参数")


class TrainingStatusResponse(BaseModel):
    """训练状态"""
    id: str
    status: str
    progress: float
    metrics: Optional[Dict[str, float]] = None
    error: Optional[str] = None


class ModelEvaluateResponse(BaseModel):
    """模型评估结果"""
    ic: float
    icir: float
    rank_ic: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float


class TrainStartResponse(BaseModel):
    """训练启动响应"""
    id: str