"""API 路由汇总注册"""

from fastapi import APIRouter

from app.api.strategy import router as strategy_router
from app.api.converter import router as converter_router
from app.api.backtest import router as backtest_router
from app.api.stock import router as stock_router
from app.api.indicator import router as indicator_router
from app.api.model import router as model_router
from app.api.factor import router as factor_router
from app.api.kronos import router as kronos_router
from app.api.ai_config import router as ai_config_router
from app.api.model_repo import router as model_repo_router
from app.api.market_data import router as market_data_router
from app.api.watchlist import router as watchlist_router
from app.api.auth import router as auth_router
from app.api.enhanced_factors import router as enhanced_factors_router
from app.api.data_quality import router as data_quality_router
from app.api.eltdx import router as eltdx_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["用户认证"])

api_router.include_router(strategy_router, prefix="/strategy", tags=["AI策略生成"])
api_router.include_router(converter_router, prefix="/converter", tags=["策略转换"])
api_router.include_router(backtest_router, prefix="/backtest", tags=["策略回测"])
api_router.include_router(stock_router, prefix="/stock", tags=["股票数据"])
api_router.include_router(indicator_router, prefix="/indicator", tags=["技术指标"])
api_router.include_router(model_router, prefix="/model", tags=["模型训练"])
api_router.include_router(factor_router, prefix="/factor", tags=["因子查询"])
api_router.include_router(kronos_router, prefix="/kronos", tags=["Kronos预测"])
api_router.include_router(ai_config_router, prefix="/ai-config", tags=["AI API配置"])
api_router.include_router(model_repo_router, prefix="/model-repo", tags=["模型仓库"])
api_router.include_router(market_data_router, prefix="/market", tags=["市场数据"])
api_router.include_router(watchlist_router, prefix="/watchlist", tags=["自选股"])
api_router.include_router(enhanced_factors_router, prefix="/factors", tags=["增强因子"])
api_router.include_router(data_quality_router, prefix="/quality", tags=["数据质量"])
api_router.include_router(eltdx_router, tags=["TDX增强数据"])