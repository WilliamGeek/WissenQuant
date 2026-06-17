"""Qlib 框架适配器 - Windows 端 HTTP 客户端模式

架构:
  Windows FastAPI ──HTTP──▶ WSL2 qlib_service (port 8100)
  
注意: 降级策略已移除，WSL2 服务为唯一依赖。
"""

import logging
import time
from typing import Optional, Dict, Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── WSL2 服务配置 ──
QLIB_SERVICE_URL = settings.QLIB_SERVICE_URL  # 默认: http://localhost:8100
QLIB_TIMEOUT = settings.QLIB_TIMEOUT  # 默认: 30s


def _http_post(url: str, data: dict) -> Optional[dict]:
    """HTTP POST 请求到 WSL2 服务"""
    try:
        import httpx
        with httpx.Client(timeout=QLIB_TIMEOUT) as client:
            resp = client.post(url, json=data)
            if resp.status_code == 200:
                return resp.json()
            logger.warning("WSL2 服务返回异常状态: %d", resp.status_code)
            return None
    except Exception as e:
        logger.warning("WSL2 服务请求失败: %s", e)
        return None


def _http_get(url: str) -> Optional[dict]:
    """HTTP GET 请求到 WSL2 服务"""
    try:
        import httpx
        with httpx.Client(timeout=QLIB_TIMEOUT) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                return resp.json()
            return None
    except Exception:
        return None


def _wsl_available() -> bool:
    """检查 WSL2 qlib 服务是否可用"""
    try:
        result = _http_get(f"{QLIB_SERVICE_URL}/health")
        return result is not None and result.get("status") in ("ok", "degraded")
    except Exception:
        return False


class _QlibAdapter:
    """Qlib 适配器：仅支持 WSL2 qlib 服务"""

    def run_backtest(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行回测

        回测流程:
        1. 优先使用已训练模型（model_id）→ 本地加载模型预测 → A 股规则撮合
        2. 其次使用即时训练模型（model_type）→ WSL2 训练 → 本地预测 → A 股规则撮合
        3. 最后使用策略代码/默认策略 → 本地数据 + 本地信号生成 → A 股规则撮合

        数据获取: 优先 WSL2，自动降级到本地 mootdx
        所有路径最终都通过本地 _simulate_trading 执行，确保 A 股规则（整手、T+1、摩擦成本）统一生效。
        """
        # 路径 1：已训练模型回测
        model_id = config.get("model_id")
        if model_id:
            if _wsl_available():
                return self._run_backtest_with_model(config, model_id)
            else:
                # 无 WSL2 时，模型回测降级为默认策略回测
                logger.warning("WSL2 不可用，模型回测降级为默认策略回测")
                return self._run_backtest_via_wsl(config)

        # 路径 2/3：通过本地数据 + 信号生成 → 本地撮合引擎
        return self._run_backtest_via_wsl(config)

    def _run_backtest_with_model(self, config: Dict[str, Any], model_id: str) -> Dict[str, Any]:
        """使用已训练模型执行回测（本地加载模型）"""
        try:
            from app.db.model_db import get_model
            import joblib
            import numpy as np
            import pandas as pd

            model = get_model(model_id)
            if not model:
                return {
                    "equity_curve": [], "drawdown_curve": [], "trades": [],
                    "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                                "max_drawdown_duration": 0, "benchmark_return": 0.0},
                    "kline_data": [],
                    "error": f"模型不存在: {model_id}",
                }

            model_file = model["model_file"]
            if not model_file:
                return {
                    "equity_curve": [], "drawdown_curve": [], "trades": [],
                    "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                                "max_drawdown_duration": 0, "benchmark_return": 0.0},
                    "kline_data": [],
                    "error": "模型文件路径为空",
                }

            # 从 WSL2 获取股票数据（优先），降级到本地 mootdx
            stock_code = config.get("stock_code", "000009")
            fields = ["$open", "$high", "$low", "$close", "$volume"]
            df = None

            if _wsl_available():
                df_raw = _http_post(f"{QLIB_SERVICE_URL}/data/fetch", {
                    "stock_code": stock_code,
                    "start_date": config.get("start_date"),
                    "end_date": config.get("end_date"),
                    "fields": fields,
                })
                if df_raw and df_raw.get("data"):
                    df = pd.DataFrame(df_raw["data"])
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)

            if df is None or df.empty:
                logger.info(f"WSL2 数据不可用，降级使用本地 mootdx 获取 {stock_code} 数据")
                from app.bridge.stock_data_adapter import StockDataAdapter
                from datetime import datetime as _dt
                sd = _dt.strptime(config.get("start_date", "2024-01-01"), "%Y-%m-%d")
                ed = _dt.strptime(config.get("end_date", "2024-12-31"), "%Y-%m-%d")
                days = max((ed - sd).days + 1, 60)
                kline = StockDataAdapter.get_kline(stock_code, days=days, freq="daily", adjust="qfq")
                if kline:
                    df = pd.DataFrame(kline)
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)

            if df is None or df.empty:
                return {
                    "equity_curve": [], "drawdown_curve": [], "trades": [],
                    "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                                "max_drawdown_duration": 0, "benchmark_return": 0.0},
                    "kline_data": [],
                    "error": "无法获取股票数据（WSL2 和本地 mootdx 均失败）",
                }

            # 构造特征（与训练时保持一致）
            df_feat = self._build_features(df)

            if len(df_feat) == 0:
                return {
                    "equity_curve": [], "drawdown_curve": [], "trades": [],
                    "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                                "max_drawdown_duration": 0, "benchmark_return": 0.0},
                    "kline_data": [],
                    "error": "特征数据为空",
                }

            # 加载模型并预测
            gbm = joblib.load(model_file)
            feature_cols = ["ret_1", "ret_5", "ret_10", "vol_5", "vol_10",
                            "ma5_bias", "ma10_bias", "ma20_bias", "volume_ratio",
                            "high_low_ratio", "price_position"]
            predictions = gbm.predict(df_feat[feature_cols].values)

            signals = pd.Series(0.0, index=df.index)
            for i, idx in enumerate(df_feat.index):
                signals.loc[idx] = np.sign(predictions[i]) if i < len(predictions) else 0.0

            # 模拟交易（含滑点、佣金、印花税、T+1 等 A 股规则）
            return self._simulate_trading(
                df, signals,
                initial_capital=config.get("initial_capital", 1_000_000),
                slippage=config.get("slippage", 0.002),
                commission_rate=config.get("commission_rate", 0.00025),
                commission_min=config.get("commission_min", 5.0),
                stamp_duty_rate=config.get("stamp_duty_rate", 0.0005),
            )

        except Exception as e:
            logger.error(f"模型回测失败: {e}", exc_info=True)
            return {
                "equity_curve": [], "drawdown_curve": [], "trades": [],
                "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                            "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                            "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                            "max_drawdown_duration": 0, "benchmark_return": 0.0},
                "kline_data": [],
                "error": f"模型回测失败: {e}",
            }

    def _run_backtest_via_wsl(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """通过 WSL2 获取数据，本地信号生成 + A 股撮合引擎执行回测

        支持三种信号来源:
        1. model_type: 即时训练模型（通过 WSL2 训练）
        2. strategy_code: 自定义策略代码
        3. 默认策略: 双均线交叉（MA5/MA20）
        
        数据获取优先级: WSL2 → 本地 mootdx
        """
        try:
            import pandas as pd
            import numpy as np

            stock_code = config.get("stock_code", "000009")
            fields = ["$open", "$high", "$low", "$close", "$volume"]
            df = None

            # 优先从 WSL2 获取数据
            if _wsl_available():
                df_raw = _http_post(f"{QLIB_SERVICE_URL}/data/fetch", {
                    "stock_code": stock_code,
                    "start_date": config.get("start_date"),
                    "end_date": config.get("end_date"),
                    "fields": fields,
                })
                if df_raw and df_raw.get("data"):
                    df = pd.DataFrame(df_raw["data"])
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)

            # 降级：使用本地 mootdx 获取数据
            if df is None or df.empty:
                logger.info(f"WSL2 数据不可用，降级使用本地 mootdx 获取 {stock_code} 数据")
                from app.bridge.stock_data_adapter import StockDataAdapter
                from datetime import datetime as dt
                sd = dt.strptime(config.get("start_date", "2024-01-01"), "%Y-%m-%d")
                ed = dt.strptime(config.get("end_date", "2024-12-31"), "%Y-%m-%d")
                days = max((ed - sd).days + 1, 60)
                kline = StockDataAdapter.get_kline(stock_code, days=days, freq="daily", adjust="qfq")
                if kline:
                    df = pd.DataFrame(kline)
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)
                    # 过滤日期范围
                    df = df[(df.index >= pd.Timestamp(config.get("start_date", "2024-01-01"))) &
                            (df.index <= pd.Timestamp(config.get("end_date", "2024-12-31")))]
                else:
                    logger.warning(f"本地 mootdx 也无法获取 {stock_code} 数据")

            if df is None or df.empty:
                return {
                    "equity_curve": [], "drawdown_curve": [], "trades": [],
                    "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                                "max_drawdown_duration": 0, "benchmark_return": 0.0},
                    "kline_data": [],
                    "error": "无法获取股票数据（WSL2 和本地 mootdx 均失败）",
                }

            # 根据配置选择信号生成方式
            signals = self._generate_signals(df, config)

            # 模拟交易（A 股规则撮合）
            return self._simulate_trading(
                df, signals,
                initial_capital=config.get("initial_capital", 1_000_000),
                slippage=config.get("slippage", 0.002),
                commission_rate=config.get("commission_rate", 0.00025),
                commission_min=config.get("commission_min", 5.0),
                stamp_duty_rate=config.get("stamp_duty_rate", 0.0005),
            )

        except Exception as e:
            logger.error(f"回测失败: {e}", exc_info=True)
            return {
                "equity_curve": [], "drawdown_curve": [], "trades": [],
                "metrics": {"total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                            "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                            "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                            "max_drawdown_duration": 0, "benchmark_return": 0.0},
                "kline_data": [],
                "error": f"回测失败: {e}",
            }

    @staticmethod
    def _generate_signals(df, config: Dict[str, Any]):
        """根据配置生成交易信号"""
        import pandas as pd
        import numpy as np

        signals = pd.Series(0.0, index=df.index)

        strategy_code = config.get("strategy_code")
        if strategy_code:
            # 执行自定义策略代码
            try:
                local_ns = {"df": df, "signals": signals, "np": np, "pd": pd}
                exec(strategy_code, {}, local_ns)
                if "signals" in local_ns:
                    signals = local_ns["signals"]
            except Exception as e:
                logger.warning(f"策略代码执行失败，使用默认策略: {e}")
                signals = _QlibAdapter._default_signals(df)
        else:
            # 默认策略：双均线交叉（MA5/MA20）
            signals = _QlibAdapter._default_signals(df)

        return signals

    @staticmethod
    def _default_signals(df):
        """默认策略信号：双均线交叉（MA5 上穿 MA20 买入，下穿卖出）"""
        import pandas as pd

        signals = pd.Series(0.0, index=df.index)
        ma5 = df["close"].rolling(5).mean()
        ma20 = df["close"].rolling(20).mean()

        # 金叉：MA5 从下方穿越 MA20
        cross_up = (ma5 > ma20) & (ma5.shift(1) <= ma20.shift(1))
        # 死叉：MA5 从上方穿越 MA20
        cross_down = (ma5 < ma20) & (ma5.shift(1) >= ma20.shift(1))

        signals[cross_up] = 1
        signals[cross_down] = -1

        return signals

    @staticmethod
    def _build_features(df):
        """构造特征（与训练时保持一致）"""
        df_feat = df.copy()
        df_feat["ret_1"] = df_feat["close"].pct_change()
        df_feat["ret_5"] = df_feat["close"].pct_change(5)
        df_feat["ret_10"] = df_feat["close"].pct_change(10)
        df_feat["vol_5"] = df_feat["ret_1"].rolling(5).std()
        df_feat["vol_10"] = df_feat["ret_1"].rolling(10).std()
        df_feat["ma5_bias"] = df_feat["close"] / df_feat["close"].rolling(5).mean() - 1
        df_feat["ma10_bias"] = df_feat["close"] / df_feat["close"].rolling(10).mean() - 1
        df_feat["ma20_bias"] = df_feat["close"] / df_feat["close"].rolling(20).mean() - 1
        df_feat["volume_ratio"] = df_feat["volume"] / df_feat["volume"].rolling(10).mean()
        df_feat["high_low_ratio"] = (df_feat["high"] - df_feat["low"]) / df_feat["close"]
        df_feat["price_position"] = (
            (df_feat["close"] - df_feat["low"].rolling(20).min())
            / (df_feat["high"].rolling(20).max() - df_feat["low"].rolling(20).min() + 1e-8)
        )
        return df_feat.dropna()

    @staticmethod
    def _simulate_trading(df, signals, initial_capital,
                          slippage=0.002, commission_rate=0.00025, commission_min=5.0,
                          stamp_duty_rate=0.0005, benchmark_prices=None):
        """模拟交易（A 股规则：整手、T+1、佣金+印花税+滑点）"""
        import numpy as np

        closes = df["close"].values
        highs = df.get("high", df["close"]).values
        lows = df.get("low", df["close"]).values
        opens = df.get("open", df["close"]).values
        dates = df.index.tolist()
        n_days = len(dates)

        # ── 状态变量 ──
        position = 0  # 持仓股数（整数）
        cash = float(initial_capital)
        equity_curve = []
        trades = []
        daily_costs = 0.0  # 当日累计费用

        # T+1 控制：记录买入日期索引，次日才可卖出
        buy_date_idx = -1  # 上次买入的日期索引

        for i, (date, signal) in enumerate(signals.items()):
            price = closes[i] if i < len(closes) else closes[-1]
            date_str = str(date)[:10]
            daily_costs = 0.0

            # 买入逻辑：信号>0 且 无持仓
            if signal > 0 and position == 0 and cash > 0:
                # 滑点加成：买入时以较高价格成交
                exec_price = price * (1 + slippage)
                # 整手交易：向下取整到100股
                raw_shares = cash / exec_price
                shares = int(raw_shares // 100) * 100
                if shares < 100:
                    shares = 0  # 资金不足100股则不交易

                if shares > 0:
                    trade_amount = shares * exec_price
                    # 佣金：按比例计算，不足5元按5元收
                    commission = max(trade_amount * commission_rate, commission_min)
                    total_cost = trade_amount + commission

                    if total_cost <= cash:
                        cash -= total_cost
                        position = shares
                        buy_date_idx = i
                        daily_costs = commission

                        trades.append({
                            "date": date_str,
                            "type": "buy",
                            "price": float(exec_price),
                            "volume": float(shares),
                            "cost": float(daily_costs),
                        })

            # 卖出逻辑：信号<0 且 有持仓 且 T+1 限制已过
            elif signal < 0 and position > 0 and i > buy_date_idx:
                # 滑点折让：卖出时以较低价格成交
                exec_price = price * (1 - slippage)
                proceeds = position * exec_price

                # 佣金
                commission = max(proceeds * commission_rate, commission_min)
                # 印花税（仅卖方）
                stamp_duty = proceeds * stamp_duty_rate
                total_deduction = commission + stamp_duty

                cash += proceeds - total_deduction
                daily_costs = total_deduction

                # 计算该笔盈亏
                # 需要回溯找到对应的买入价格
                buy_trade = None
                for t in reversed(trades):
                    if t["type"] == "buy" and t["volume"] == position:
                        buy_trade = t
                        break

                profit_pct = 0.0
                if buy_trade:
                    profit_pct = (exec_price - buy_trade["price"]) / buy_trade["price"]

                trades.append({
                    "date": date_str,
                    "type": "sell",
                    "price": float(exec_price),
                    "volume": float(position),
                    "cost": float(daily_costs),
                    "profit": float(profit_pct),
                })
                position = 0

            # 当日净值 = 现金 + 持仓市值（按收盘价计算）
            mark_price = closes[i] if i < len(closes) else closes[-1]
            current_value = cash + position * mark_price
            equity_curve.append({"date": date_str, "value": float(current_value)})

        # ── 计算绩效指标 ──
        final_value = equity_curve[-1]["value"] if equity_curve else initial_capital
        total_return = (final_value - initial_capital) / initial_capital

        values = [p["value"] for p in equity_curve]

        # 回撤序列
        if values:
            peak_arr = np.maximum.accumulate(values)
            drawdowns = np.array(values) / np.array(peak_arr) - 1
        else:
            drawdowns = np.array([0])

        drawdown_curve = [{"date": equity_curve[i]["date"], "value": float(drawdowns[i])}
                          for i in range(len(equity_curve))]

        # 日收益率
        daily_returns = np.diff(values) / np.array(values[:-1]) if len(values) > 1 else np.array([0])

        # 胜率（统计卖出交易的盈亏）
        sell_trades = [t for t in trades if t["type"] == "sell"]
        profitable = sum(1 for t in sell_trades if t.get("profit", 0) > 0)
        win_rate = profitable / len(sell_trades) if sell_trades else 0

        # ── 基准对比与 Alpha/Beta ──
        benchmark_returns_arr = None
        if benchmark_prices is not None and len(benchmark_prices) == len(values):
            bench_vals = np.array(benchmark_prices)
            benchmark_returns = np.diff(bench_vals) / bench_vals[:-1] if len(bench_vals) > 1 else np.array([0])
            benchmark_total_return = float((bench_vals[-1] / bench_vals[0] - 1)) if bench_vals[0] > 0 else 0
            benchmark_returns_arr = benchmark_returns

            # 计算 Beta
            if len(daily_returns) > 2 and len(benchmark_returns) > 2:
                cov_mat = np.cov(daily_returns, benchmark_returns)
                var_bench = cov_mat[1, 1]
                beta = float(cov_mat[0, 1] / max(var_bench, 1e-12))
                # 计算 Alpha（年化）
                mean_daily_strategy = float(np.mean(daily_returns))
                mean_daily_bench = float(np.mean(benchmark_returns))
                alpha = float((mean_daily_strategy - beta * mean_daily_bench) * 252)
            else:
                beta = 1.0
                alpha = 0.0
        else:
            benchmark_total_return = 0.0
            beta = 0.0
            alpha = 0.0

        # ── 夏普比率（负值也要正常显示） ──
        n_trading_days = max(n_days, 1)
        if len(daily_returns) > 1:
            mean_ret = float(np.mean(daily_returns))
            std_ret = float(np.std(daily_returns))
            sharpe_ratio = float((mean_ret / max(std_ret, 1e-12)) * np.sqrt(252))
        else:
            sharpe_ratio = 0.0

        # 年化收益
        annual_return = float((1 + total_return) ** (252 / n_trading_days) - 1) if n_trading_days > 0 else 0.0

        # 最大回撤
        max_drawdown = float(np.min(drawdowns)) if len(drawdowns) > 0 else 0.0

        # ── Calmar 比率 ──
        calmar_ratio = float(annual_return / max(abs(max_drawdown), 1e-8)) if abs(max_drawdown) > 1e-8 else 0.0

        # ── 最长回撤恢复天数 ──
        max_dd_duration = 0
        if len(drawdowns) > 0:
            dd_start = None
            for j in range(len(drawdowns)):
                if drawdowns[j] < 0 and dd_start is None:
                    dd_start = j
                elif drawdowns[j] >= 0 and dd_start is not None:
                    duration = j - dd_start
                    max_dd_duration = max(max_dd_duration, duration)
                    dd_start = None
            # 如果回撤一直未恢复
            if dd_start is not None:
                max_dd_duration = max(max_dd_duration, len(drawdowns) - 1 - dd_start)

        # ── K 线数据（前端叠加显示） ──
        kline_data = []
        for i in range(n_days):
            kline_data.append({
                "date": str(dates[i])[:10] if i < len(dates) else equity_curve[-1]["date"],
                "open": float(opens[i]) if i < len(opens) else 0,
                "high": float(highs[i]) if i < len(highs) else 0,
                "low": float(lows[i]) if i < len(lows) else 0,
                "close": float(closes[i]) if i < len(closes) else 0,
            })

        metrics = {
            "total_return": float(total_return),
            "annual_return": float(annual_return),
            "sharpe_ratio": float(sharpe_ratio),
            "max_drawdown": float(max_drawdown),
            "win_rate": float(win_rate),
            "total_trades": len(trades),
            "alpha": float(alpha),
            "beta": float(beta),
            "calmar_ratio": float(calmar_ratio),
            "max_drawdown_duration": int(max_dd_duration),
            "benchmark_return": float(benchmark_total_return),
        }

        return {
            "equity_curve": equity_curve,
            "drawdown_curve": drawdown_curve,
            "trades": trades,
            "metrics": metrics,
            "kline_data": kline_data,
        }

    def train_model(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """训练模型（通过 WSL2 qlib 服务）"""
        if not _wsl_available():
            return {
                "status": "failed",
                "error": "WSL2 Qlib 服务不可用，请检查服务是否启动",
            }

        url = f"{QLIB_SERVICE_URL}/model/train"
        result = _http_post(url, {
            "model_type": config.get("model_type", "lightgbm"),
            "train_start": config.get("train_start", "2023-01-01"),
            "train_end": config.get("train_end", "2024-06-30"),
            "valid_start": config.get("valid_start", "2024-07-01"),
            "valid_end": config.get("valid_end", "2024-12-31"),
            "stock_code": config.get("stock_code"),
        })

        if result is None or "id" not in result:
            return {
                "status": "failed",
                "error": "WSL2 训练服务请求失败",
            }

        # 轮询训练状态，最多等待 120 秒
        training_id = result["id"]
        for _ in range(120):
            time.sleep(1)
            status = _http_get(f"{QLIB_SERVICE_URL}/model/status/{training_id}")
            if status and status.get("status") in ("completed", "failed"):
                metrics = status.get("metrics", {})
                if status["status"] == "completed":
                    evaluate = _http_get(f"{QLIB_SERVICE_URL}/model/evaluate/{training_id}")
                    if evaluate:
                        metrics.update(evaluate)

                    # 注册模型到本地 SQLite
                    model_path = status.get("model_path", "")
                    if model_path:
                        from app.db.model_db import insert_model
                        insert_model(
                            training_id=training_id,
                            model_type=status.get("model_type", config.get("model_type", "lightgbm")),
                            config=config,
                            metrics=metrics,
                            model_file=model_path,
                            stock_code=status.get("stock_code", ""),
                        )
                        logger.info(f"WSL2 模型已注册到本地数据库: {training_id}")

                return {
                    "status": status["status"],
                    "training_id": training_id,
                    "metrics": metrics,
                    "model_path": status.get("model_path"),
                    "error": status.get("error"),
                }

        return {"status": "failed", "error": "训练超时"}

    def list_factors(self) -> Dict[str, Any]:
        """获取因子列表"""
        if not _wsl_available():
            return {"factors": [], "total": 0, "error": "WSL2 Qlib 服务不可用"}

        url = f"{QLIB_SERVICE_URL}/factors/list"
        result = _http_get(url)
        return result if result else {"factors": [], "total": 0}


qlib_adapter = _QlibAdapter()
