"""模型训练 API 路由 (基于 Qlib workflow)"""

import logging
from fastapi import APIRouter, HTTPException

from app.schemas.model import (
    ModelTrainRequest,
    TrainStartResponse,
    TrainingStatusResponse,
    ModelEvaluateResponse,
)
from app.services.model_service import model_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/train", response_model=TrainStartResponse)
async def start_training(req: ModelTrainRequest):
    """启动模型训练"""
    try:
        training_id = model_service.start_training(req.model_dump())
        return TrainStartResponse(id=training_id)
    except Exception as e:
        logger.error(f"启动训练失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{training_id}", response_model=TrainingStatusResponse)
async def get_training_status(training_id: str):
    """获取训练状态"""
    status = model_service.get_status(training_id)
    if status is None:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    return status


@router.get("/evaluate/{training_id}", response_model=ModelEvaluateResponse)
async def evaluate_model(training_id: str):
    """获取模型评估结果"""
    result = model_service.evaluate(training_id)
    if result is None:
        raise HTTPException(status_code=404, detail="评估结果不存在")
    return result