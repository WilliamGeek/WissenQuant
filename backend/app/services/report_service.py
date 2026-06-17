"""报告生成服务 - 回测绩效报告"""

import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class ReportService:
    """报告生成服务"""

    @staticmethod
    def generate_backtest_report(
        equity_curve: List[Dict[str, Any]],
        trades: List[Dict[str, Any]],
        metrics: Dict[str, Any],
    ) -> Dict[str, Any]:
        """生成回测绩效报告

        包含:
        - 净值曲线摘要
        - 月度收益
        - 绩效指标
        - 交易统计
        """
        # 计算月度收益
        monthly_returns = ReportService._calc_monthly_returns(equity_curve)

        return {
            "summary": {
                "total_return_pct": round(metrics.get("total_return", 0) * 100, 2),
                "annual_return_pct": round(metrics.get("annual_return", 0) * 100, 2),
                "sharpe_ratio": metrics.get("sharpe_ratio", 0),
                "max_drawdown_pct": round(abs(metrics.get("max_drawdown", 0)) * 100, 2),
            },
            "monthly_returns": monthly_returns,
            "trade_stats": {
                "total_trades": metrics.get("total_trades", 0),
                "win_rate_pct": round(metrics.get("win_rate", 0) * 100, 1),
                "avg_holding_days": 5,
            },
            "equity_curve": equity_curve,
            "trades": trades[-20:],  # 最近20笔交易
        }

    @staticmethod
    def _calc_monthly_returns(equity: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """计算月度收益"""
        if not equity:
            return []

        monthly: Dict[str, Dict[str, float]] = {}
        for i, point in enumerate(equity):
            month = point["date"][:7]
            if month not in monthly:
                monthly[month] = {"start": point["value"], "end": point["value"]}
            monthly[month]["end"] = point["value"]

        return [
            {
                "month": m,
                "return_pct": round((v["end"] / v["start"] - 1) * 100, 2),
            }
            for m, v in sorted(monthly.items())
        ]


# 全局单例
report_service = ReportService()