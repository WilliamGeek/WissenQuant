"""AI策略生成 API 路由"""

import logging
import time
from fastapi import APIRouter, HTTPException

from app.schemas.strategy import (
    StrategyGenerateRequest,
    StrategyGenerateResponse,
    StrategyListItem,
)
from app.services.ai_service import ai_service
from app.services.strategy_store import strategy_store

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/generate", response_model=StrategyGenerateResponse)
async def generate_strategy(req: StrategyGenerateRequest):
    """生成量化策略代码 (OpenAI 兼容接口)"""
    api_start = time.time()
    try:
        result = await ai_service.generate(
            description=req.description,
            platform=req.platform,
            style=req.style,
        )
        api_elapsed = time.time() - api_start
        logger.info(f"策略生成完成, 耗时={api_elapsed:.1f}s, 代码长度={len(result['code'])}")
        # 保存到本地存储
        strategy_store.add(req.description, result["code"], req.platform)
        return StrategyGenerateResponse(**result)
    except Exception as e:
        api_elapsed = time.time() - api_start
        logger.error(f"策略生成异常, 耗时={api_elapsed:.1f}s: {e}")
        raise HTTPException(status_code=500, detail=f"策略生成失败: {str(e)}")


@router.get("/history", response_model=list[StrategyListItem])
async def get_history():
    """获取策略生成历史"""
    return strategy_store.list_all()