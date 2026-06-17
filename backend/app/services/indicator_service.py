"""技术指标计算服务

支持指标: MACD, RSI, 布林带, KDJ, MA
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class IndicatorService:
    """技术指标计算服务"""

    SUPPORTED = ["macd", "rsi", "boll", "kdj", "ma", "volume"]

    def calculate(
        self, code: str, indicator: str, days: int = 120, params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """计算技术指标"""
        indicator = indicator.lower()
        if indicator not in self.SUPPORTED:
            raise ValueError(f"不支持的指标: {indicator}，支持: {self.SUPPORTED}")

        # 获取价格数据
        from app.bridge.stock_data_adapter import stock_data_adapter
        kline = stock_data_adapter.get_kline(code, days)
        closes = np.array([k["close"] for k in kline])
        highs = np.array([k["high"] for k in kline])
        lows = np.array([k["low"] for k in kline])
        volumes = np.array([k["volume"] for k in kline])
        dates = [k["date"] for k in kline]

        if indicator == "macd":
            values = self._calc_macd(closes, params or {})
        elif indicator == "rsi":
            values = self._calc_rsi(closes, params or {})
        elif indicator == "boll":
            values = self._calc_boll(closes, params or {})
        elif indicator == "kdj":
            result = self._calc_kdj(highs, lows, closes, params or {})
            return {"dates": dates, "values": result, "name": "KDJ"}
        elif indicator == "ma":
            result = self._calc_ma_all(closes, params or {})
            return {"dates": dates, "values": result, "name": "MA"}
        elif indicator == "volume":
            values = volumes.tolist()
        else:
            values = closes.tolist()

        return {"dates": dates, "values": values, "name": indicator.upper()}

    def _calc_ma(self, data: np.ndarray, period: int) -> List[Optional[float]]:
        """计算移动均线"""
        result = []
        for i in range(len(data)):
            if i < period - 1:
                result.append(None)
            else:
                result.append(float(np.mean(data[i - period + 1 : i + 1])))
        return result

    def _calc_ma_all(self, closes: np.ndarray, params: Dict) -> Dict[str, List[Optional[float]]]:
        """计算多周期均线"""
        return {
            "MA5": self._calc_ma(closes, 5),
            "MA10": self._calc_ma(closes, 10),
            "MA20": self._calc_ma(closes, 20),
            "MA60": self._calc_ma(closes, 60),
        }

    def _calc_macd(self, closes: np.ndarray, params: Dict) -> Dict[str, List[Optional[float]]]:
        """计算MACD"""
        fast = int(params.get("fast", 12))
        slow = int(params.get("slow", 26))
        signal = int(params.get("signal", 9))

        ema_fast = self._calc_ema(closes, fast)
        ema_slow = self._calc_ema(closes, slow)
        dif = [None if a is None or b is None else a - b for a, b in zip(ema_fast, ema_slow)]
        dea = self._calc_ema(np.array([d if d is not None else 0 for d in dif]), signal)
        macd_hist = [None if d is None or a is None else 2 * (d - a) for d, a in zip(dif, dea)]

        return {"DIF": dif, "DEA": dea, "MACD": macd_hist}

    def _calc_ema(self, data: np.ndarray, period: int) -> List[Optional[float]]:
        """计算EMA"""
        k = 2 / (period + 1)
        result: List[Optional[float]] = []
        last_valid: Optional[float] = None
        for i in range(len(data)):
            if i == 0:
                result.append(float(data[i]))
                last_valid = float(data[i])
            elif i < period - 1:
                result.append(None)
            else:
                if last_valid is None:
                    last_valid = float(data[i])
                val = data[i] * k + last_valid * (1 - k)
                result.append(float(val))
                last_valid = float(val)
        return result

    def _calc_rsi(self, closes: np.ndarray, params: Dict) -> List[Optional[float]]:
        """计算RSI"""
        period = int(params.get("period", 14))
        deltas = np.diff(closes)
        result = [None]

        for i in range(period, len(deltas) + 1):
            gains = deltas[i - period : i][deltas[i - period : i] > 0].sum()
            losses = -deltas[i - period : i][deltas[i - period : i] < 0].sum()
            if losses == 0:
                result.append(100.0)
            else:
                rs = gains / losses
                result.append(float(100 - 100 / (1 + rs)))

        while len(result) < len(closes):
            result.insert(1, None)
        return result[-len(closes):]

    def _calc_boll(self, closes: np.ndarray, params: Dict) -> Dict[str, List[Optional[float]]]:
        """计算布林带"""
        period = int(params.get("period", 20))
        std_mult = params.get("std_mult", 2)

        mid = self._calc_ma(closes, period)
        upper = []
        lower = []
        for i in range(len(closes)):
            if i < period - 1:
                upper.append(None)
                lower.append(None)
            else:
                std = np.std(closes[i - period + 1 : i + 1])
                upper.append(mid[i] + std_mult * std)  # type: ignore
                lower.append(mid[i] - std_mult * std)  # type: ignore

        return {"MID": mid, "UPPER": upper, "LOWER": lower}

    def _calc_kdj(self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, params: Dict) -> Dict[str, List[Optional[float]]]:
        """计算KDJ"""
        n = int(params.get("n", 9))
        k_result = [None] * len(closes)
        d_result = [None] * len(closes)
        j_result = [None] * len(closes)

        k = 50.0
        d = 50.0

        for i in range(n - 1, len(closes)):
            hh = float(np.max(highs[i - n + 1 : i + 1]))
            ll = float(np.min(lows[i - n + 1 : i + 1]))
            if hh != ll:
                rsv = (closes[i] - ll) / (hh - ll) * 100
            else:
                rsv = 50.0
            k = 2 / 3 * k + 1 / 3 * rsv
            d = 2 / 3 * d + 1 / 3 * k
            k_result[i] = float(k)
            d_result[i] = float(d)
            j_result[i] = float(3 * k - 2 * d)

        return {"K": k_result, "D": d_result, "J": j_result}

    def list_all(self) -> List[str]:
        """获取所有支持的指标"""
        return self.SUPPORTED


# 全局单例
indicator_service = IndicatorService()