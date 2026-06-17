"""回测 API 路由 (基于 Qlib 引擎)"""

import logging
from fastapi import APIRouter

from app.schemas.backtest import BacktestRunRequest, BacktestResultResponse, DataPreviewResponse
from app.services.backtest_service import backtest_service
from app.bridge.stock_data_adapter import StockDataAdapter

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/fetch-data", response_model=DataPreviewResponse)
async def fetch_data(stock_code: str, start_date: str, end_date: str, adjust: str = "qfq"):
    """预拉取股票数据（用于前端确认数据可用）"""
    try:
        # 计算天数
        from datetime import datetime
        sd = datetime.strptime(start_date, "%Y-%m-%d")
        ed = datetime.strptime(end_date, "%Y-%m-%d")
        days = max((ed - sd).days + 1, 60)
        
        kline = StockDataAdapter.get_kline(stock_code, days=days, freq="daily", adjust=adjust)
        
        # 获取股票名称
        quotes = StockDataAdapter.get_realtime_quote([stock_code])
        name = quotes[0]["name"] if quotes else stock_code
        
        return {"name": name, "count": len(kline)}
    except Exception as e:
        logger.error(f"数据预拉取失败: {e}")
        # 即使失败也返回基本信息
        return {"name": stock_code, "count": 0}


@router.post("/run", response_model=BacktestResultResponse)
async def run_backtest(req: BacktestRunRequest):
    """执行回测 (调用 qlib 引擎)"""
    result = backtest_service.execute(req.model_dump())
    return BacktestResultResponse(**result)


@router.get("/result/{backtest_id}")
async def get_backtest_result(backtest_id: str):
    """获取回测结果"""
    return {"id": backtest_id, "status": "not_implemented"}
