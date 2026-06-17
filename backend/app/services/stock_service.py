"""股票数据服务 - 封装 a-stock-data 适配器"""

import logging
from typing import List, Dict, Any, Optional

from app.bridge.stock_data_adapter import stock_data_adapter

logger = logging.getLogger(__name__)


class StockService:
    """股票数据服务"""

    def get_kline(self, code: str, days: int, adjust: str = "none") -> List[Dict[str, Any]]:
        """获取K线数据"""
        return stock_data_adapter.get_kline(code, days, adjust=adjust)

    def get_quote(self, code: str) -> Optional[Dict[str, Any]]:
        """获取实时行情"""
        results = stock_data_adapter.get_realtime_quote([code])
        return results[0] if results else None

    def search(self, keyword: str) -> List[Dict[str, str]]:
        """搜索股票"""
        return stock_data_adapter.search_stock(keyword)

    def get_northbound_flow(self, days: int) -> List[Dict[str, Any]]:
        """获取北向资金流向"""
        return stock_data_adapter.get_northbound_flow(days)


# 全局单例
stock_service = StockService()