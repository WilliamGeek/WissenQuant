"""回测服务 - 封装 Qlib 回测引擎"""

import logging
from typing import Dict, Any

from app.bridge.qlib_adapter import qlib_adapter

logger = logging.getLogger(__name__)


class BacktestService:
    """回测服务 - 调用 qlib_adapter 执行回测并格式化结果"""

    def execute(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行回测

        参数:
            config: {stock_code, start_date, end_date, initial_capital, strategy_code, ...}

        返回:
            标准化的回测结果
        """
        logger.info(f"执行回测: {config.get('stock_code')} {config.get('start_date')}~{config.get('end_date')}")
        result = qlib_adapter.run_backtest(config)
        return self._normalize_result(result)

    @staticmethod
    def _normalize_result(raw: Dict[str, Any]) -> Dict[str, Any]:
        """标准化回测结果格式"""
        metrics = raw.get("metrics", {})
        # 确保所有新增指标都有默认值
        metrics.setdefault("alpha", 0.0)
        metrics.setdefault("beta", 0.0)
        metrics.setdefault("calmar_ratio", 0.0)
        metrics.setdefault("max_drawdown_duration", 0)
        metrics.setdefault("benchmark_return", 0.0)

        return {
            "equity_curve": raw.get("equity_curve", []),
            "drawdown_curve": raw.get("drawdown_curve", []),
            "trades": raw.get("trades", []),
            "metrics": metrics,
            "kline_data": raw.get("kline_data", []),
            "error": raw.get("error"),
        }


# 全局单例
backtest_service = BacktestService()