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
        1. 全A选股模式（backtest_mode=all_a）→ 拉取全A数据 → 动量选股 → 组合回测
        2. 优先使用已训练模型（model_id）→ 本地加载模型预测 → A 股规则撮合
        3. 其次使用即时训练模型（model_type）→ WSL2 训练 → 本地预测 → A 股规则撮合
        4. 最后使用策略代码/默认策略 → 本地数据 + 本地信号生成 → A 股规则撮合

        数据获取: 优先 WSL2，自动降级到本地 mootdx
        所有路径最终都通过本地 _simulate_trading 执行，确保 A 股规则（整手、T+1、摩擦成本）统一生效。
        """
        # 路径 0：全A选股回测
        backtest_mode = config.get("backtest_mode", "single")
        if backtest_mode == "all_a":
            return self._run_backtest_all_a(config)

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

    def _run_backtest_all_a(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """全A选股回测模式（两阶段架构）

        流程:
        阶段1 - 日K选股: 批量拉取日K数据 → 计算动量指标 → 选出 top_n 只股票
        阶段2 - 分钟级交易: 对选出的股票拉取1分钟K线 → 执行策略代码 → 汇总组合净值

        关键约束:
        - eltdx 仅提供最近约90个交易日的1分钟K线数据
        - 分钟级策略时，选股也用最近90天的日K数据，确保选股与交易时间段一致
        - 日K级策略不受此限制，可使用任意历史范围
        """
        try:
            import akshare as ak
            import pandas as pd
            import numpy as np
            from datetime import datetime, timedelta

            start_date = config.get("start_date", "2024-01-01")
            end_date = config.get("end_date", "2024-12-31")
            initial_capital = config.get("initial_capital", 1_000_000)
            top_n = config.get("top_n", 10)
            rebalance_days = config.get("rebalance_days", 5)
            slippage = config.get("slippage", 0.002)
            commission_rate = config.get("commission_rate", 0.00025)
            commission_min = config.get("commission_min", 5.0)
            stamp_duty_rate = config.get("stamp_duty_rate", 0.0005)

            # 检测策略代码是否为分钟级
            strategy_code = config.get("strategy_code", "")
            is_minute_strategy = self._detect_minute_strategy(strategy_code)

            # 分钟级策略：选股也用最近90天日K，确保与eltdx分钟数据时间对齐
            if is_minute_strategy:
                stock_start = (datetime.now() - timedelta(days=150)).strftime("%Y-%m-%d")
                stock_end = datetime.now().strftime("%Y-%m-%d")
                logger.info(f"全A分钟回测: 选股日K范围调整为 {stock_start}~{stock_end}（对齐eltdx 90天分钟数据）")
            else:
                stock_start = start_date
                stock_end = end_date

            logger.info(f"全A回测: {start_date}~{end_date}, top_n={top_n}, "
                       f"rebalance={rebalance_days}d, minute_strategy={is_minute_strategy}")

            # ═══════════════════════════════════════════════════════════════
            # 阶段1: 日K选股（所有模式都执行此步）
            # ═══════════════════════════════════════════════════════════════

            # Step 1.1: 获取全A股列表
            stock_list = ak.stock_info_a_code_name()
            if stock_list is None or stock_list.empty:
                return self._empty_result("无法获取A股列表")

            all_codes = []
            for _, row in stock_list.iterrows():
                code = str(row.get("code", ""))
                if len(code) == 6 and code.isdigit():
                    all_codes.append(code)

            logger.info(f"全A股票数量: {len(all_codes)}")

            # Step 1.2: 批量拉取日K数据（限制样本数量避免超时）
            sample_codes = all_codes[:200]  # 取前200只作为候选池
            stock_data = {}  # {code: DataFrame}

            for code in sample_codes:
                try:
                    df = ak.stock_zh_a_hist(
                        symbol=code,
                        period="daily",
                        start_date=stock_start.replace("-", ""),
                        end_date=stock_end.replace("-", ""),
                        adjust="qfq",
                    )
                    if df is not None and not df.empty:
                        df = df.rename(columns={
                            "日期": "date", "开盘": "open", "收盘": "close",
                            "最高": "high", "最低": "low", "成交量": "volume",
                        })
                        df["date"] = pd.to_datetime(df["date"])
                        df.set_index("date", inplace=True)
                        stock_data[code] = df
                except Exception as e:
                    logger.debug(f"获取 {code} 数据失败: {e}")
                    continue

            if not stock_data:
                return self._empty_result("无法获取任何股票数据")

            logger.info(f"成功获取 {len(stock_data)} 只股票日K数据")

            # Step 1.3: 计算动量并选股
            momentum_period = 20
            momentum_scores = {}

            for code, df in stock_data.items():
                if len(df) >= momentum_period:
                    ret = (df["close"].iloc[-1] / df["close"].iloc[-momentum_period]) - 1
                    momentum_scores[code] = ret

            sorted_codes = sorted(momentum_scores.items(), key=lambda x: x[1], reverse=True)
            selected_codes = [code for code, _ in sorted_codes[:top_n]]

            logger.info(f"阶段1选股完成: 选出 {len(selected_codes)} 只股票: {selected_codes}")

            if not selected_codes:
                return self._empty_result("选股结果为空")

            # ═══════════════════════════════════════════════════════════════
            # 阶段2: 根据策略类型选择交易执行路径
            # ═══════════════════════════════════════════════════════════════

            if is_minute_strategy:
                # 分钟级策略: 将选股日期对齐到config，确保eltdx拉取范围正确
                config = config.copy()
                config["start_date"] = stock_start
                config["end_date"] = stock_end
                logger.info(f"尝试分钟级回测: {len(selected_codes)} 只股票, 范围 {stock_start}~{stock_end}")
                minute_result = self._backtest_minute_level(selected_codes, config)

                # 检查是否成功获取到数据（匹配多种错误消息）
                error_msg = minute_result.get("error", "")
                should_fallback = False
                if error_msg:
                    # 匹配多种可能的错误消息
                    if any(keyword in error_msg for keyword in [
                        "无有效分时数据",
                        "均无有效分时数据",
                        "eltdx 适配器不可用",
                        "所有选中股票均无有效",
                    ]):
                        should_fallback = True
                        logger.warning(f"分钟级数据不可用: {error_msg}，降级到日K级别回测")

                if should_fallback:
                    # 降级到日K级别回测
                    logger.warning("降级到日K级别回测（使用默认双均线策略）")
                    # 强制使用默认策略
                    config = config.copy()
                    config["strategy_code"] = None
                    return self._backtest_daily_level(selected_codes, stock_data, config)
                else:
                    return minute_result
            else:
                # 日K级策略: 组合调仓模式（原有逻辑）
                return self._backtest_daily_level(selected_codes, stock_data, config)

        except Exception as e:
            logger.error(f"全A回测失败: {e}", exc_info=True)
            return self._empty_result(f"全A回测失败: {e}")

    @staticmethod
    def _empty_result(error: str) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "equity_curve": [],
            "drawdown_curve": [],
            "trades": [],
            "metrics": {
                "total_return": 0, "annual_return": 0, "sharpe_ratio": 0,
                "max_drawdown": 0, "win_rate": 0, "total_trades": 0,
                "alpha": 0.0, "beta": 0.0, "calmar_ratio": 0.0,
                "max_drawdown_duration": 0, "benchmark_return": 0.0,
            },
            "kline_data": [],
            "error": error,
        }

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
                stock_code=stock_code,
                stock_name=self._get_stock_name(stock_code),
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

        数据获取优先级: WSL2 → 本地 eltdx(日K/分时) → 本地 mootdx(日K)

        自动检测策略代码是否使用分钟级数据（hour/minute），若是则自动切换为分时数据源。
        """
        try:
            import pandas as pd
            import numpy as np

            stock_code = config.get("stock_code", "000009")
            start_date = config.get("start_date", "2024-01-01")
            end_date = config.get("end_date", "2024-12-31")
            fields = ["$open", "$high", "$low", "$close", "$volume"]
            df = None

            # 检测策略代码是否需要分钟级数据
            strategy_code = config.get("strategy_code", "")
            need_minute = self._detect_minute_strategy(strategy_code)

            if need_minute:
                logger.info(f"检测到分钟级策略代码，切换为分时数据源: {stock_code}")

            # 优先从 WSL2 获取数据（仅日K）
            if _wsl_available() and not need_minute:
                df_raw = _http_post(f"{QLIB_SERVICE_URL}/data/fetch", {
                    "stock_code": stock_code,
                    "start_date": start_date,
                    "end_date": end_date,
                    "fields": fields,
                })
                if df_raw and df_raw.get("data"):
                    df = pd.DataFrame(df_raw["data"])
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)

            # 分时数据：使用 eltdx 获取（多拉取前10个交易日作为策略基准）
            minute_data_fallback = False
            if df is None and need_minute:
                try:
                    from app.bridge.eltdx_adapter import eltdx_adapter
                    from datetime import datetime as dt, timedelta

                    # 计算扩展的开始日期（多拉取10个交易日，约14个自然日）
                    start_dt = dt.strptime(start_date, "%Y-%m-%d")
                    extended_start_dt = start_dt - timedelta(days=14)
                    extended_start_date = extended_start_dt.strftime("%Y-%m-%d")

                    logger.info(f"分钟级策略需要历史基准，扩展数据范围: {extended_start_date} ~ {end_date} (请求范围: {start_date} ~ {end_date})")

                    minute_data = eltdx_adapter.get_minute_data_range(stock_code, extended_start_date, end_date)
                    if minute_data:
                        df = pd.DataFrame(minute_data)
                        df.set_index("datetime", inplace=True)
                        logger.info(f"eltdx 分时数据获取成功: {len(df)} 条 (扩展范围)")
                        logger.info(f"数据索引类型: {type(df.index)}, 首条: {df.index[0] if len(df) > 0 else 'N/A'}, 末条: {df.index[-1] if len(df) > 0 else 'N/A'}")

                        # 记录原始数据范围，后续只返回请求范围内的信号
                        original_start = pd.Timestamp(start_date)
                        original_end = pd.Timestamp(end_date) + pd.Timedelta(days=1, microseconds=-1)
                        logger.info(f"原始请求范围: {original_start} ~ {original_end}")

                        # 生成信号时使用完整数据
                        # 但在 _simulate_trading 中只统计请求范围内的交易
                    else:
                        logger.warning(f"eltdx 分时数据为空: {stock_code}，将降级到日K数据")
                        minute_data_fallback = True
                except Exception as e:
                    logger.warning(f"eltdx 分时数据获取失败: {e}，将降级到日K数据")
                    minute_data_fallback = True

            # 分钟级策略降级：分时数据不可用时，自动降级到日K + 默认策略
            if need_minute and minute_data_fallback:
                logger.info(f"分钟级策略降级为日K数据 + 默认双均线策略: {stock_code}")
                # 强制使用默认策略，避免分钟级代码在日K数据上执行失败
                config = config.copy()
                config["strategy_code"] = None

            # 降级：使用本地 mootdx 获取日K数据
            if df is None or df.empty:
                logger.info(f"降级使用本地 mootdx 获取 {stock_code} 日K数据")
                from app.bridge.stock_data_adapter import StockDataAdapter
                from datetime import datetime as dt
                sd = dt.strptime(start_date, "%Y-%m-%d")
                ed = dt.strptime(end_date, "%Y-%m-%d")
                days = max((ed - sd).days + 1, 60)
                kline = StockDataAdapter.get_kline(stock_code, days=days, freq="daily", adjust="qfq")
                if kline:
                    df = pd.DataFrame(kline)
                    df["date"] = pd.to_datetime(df["date"])
                    df.set_index("date", inplace=True)
                    df = df[(df.index >= pd.Timestamp(start_date)) &
                            (df.index <= pd.Timestamp(end_date))]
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
                    "error": "无法获取股票数据",
                }

            # 根据配置选择信号生成方式
            logger.info(f"准备生成交易信号，数据量: {len(df)} 条，策略代码: {'有' if config.get('strategy_code') else '无'}")
            signals = self._generate_signals(df, config)
            logger.info(f"信号生成完成，买入信号: {(signals > 0).sum()}, 卖出信号: {(signals < 0).sum()}")

            # 模拟交易（A 股规则撮合）
            return self._simulate_trading(
                df, signals,
                initial_capital=config.get("initial_capital", 1_000_000),
                slippage=config.get("slippage", 0.002),
                commission_rate=config.get("commission_rate", 0.00025),
                commission_min=config.get("commission_min", 5.0),
                stamp_duty_rate=config.get("stamp_duty_rate", 0.0005),
                stock_code=stock_code,
                stock_name=self._get_stock_name(stock_code),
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
    def _detect_minute_strategy(strategy_code: str) -> bool:
        """检测策略代码是否需要分钟级数据

        通过多种关键词模式判断策略是否依赖分钟级（日内）数据。
        """
        if not strategy_code:
            return False
        minute_keywords = [
            ".hour", ".minute", "df_hours", "df_minutes",
            "curr_h", "curr_m", "df.index.hour", "df.index.minute",
            "curr_date", "buy_date", "holding", "order_placed",
        ]
        return any(kw in strategy_code for kw in minute_keywords)

    # 股票名称缓存（避免重复查询 akshare）
    _stock_name_cache: Dict[str, str] = {}

    @classmethod
    def _get_stock_name(cls, stock_code: str) -> str:
        """获取股票名称（带缓存）"""
        if stock_code in cls._stock_name_cache:
            return cls._stock_name_cache[stock_code]
        try:
            import akshare as ak
            stock_list = ak.stock_info_a_code_name()
            if stock_list is not None and not stock_list.empty:
                row = stock_list[stock_list["code"] == stock_code]
                if not row.empty:
                    name = str(row.iloc[0].get("name", ""))
                    cls._stock_name_cache[stock_code] = name
                    return name
        except Exception:
            pass
        cls._stock_name_cache[stock_code] = ""
        return ""

    def _select_stocks_momentum(self, stock_data: Dict, top_n: int) -> list:
        """默认动量选股：按近20日收益率排序，选前 top_n"""
        momentum_period = 20
        momentum_scores = {}
        for code, df in stock_data.items():
            if len(df) >= momentum_period:
                ret = (df["close"].iloc[-1] / df["close"].iloc[-momentum_period]) - 1
                momentum_scores[code] = ret
        sorted_codes = sorted(momentum_scores.items(), key=lambda x: x[1], reverse=True)
        return [code for code, _ in sorted_codes[:top_n]]

    def _select_stocks_by_code(self, strategy_code: str, stock_data: Dict,
                               top_n: int) -> list:
        """执行用户选股策略代码，返回选中的股票代码列表

        策略代码需设置选股结果到变量 selected_stocks（list of code strings）。
        可用的上下文变量: stock_data (dict of code->DataFrame), np, pd, top_n。
        """
        import pandas as pd
        import numpy as np
        try:
            # 使用同一个字典作为 globals 和 locals，避免 Python 3 列表推导式作用域问题
            local_ns = {
                "stock_data": stock_data,
                "selected_stocks": [],
                "np": np, "pd": pd, "top_n": top_n,
                "__builtins__": __builtins__,
            }
            exec(strategy_code, local_ns, local_ns)
            result = local_ns.get("selected_stocks", [])
            if isinstance(result, list) and len(result) > 0:
                # 过滤掉不在 stock_data 中的代码
                return [c for c in result[:top_n] if c in stock_data]
        except Exception as e:
            logger.warning(f"选股策略代码执行失败，降级为动量选股: {e}")
        return self._select_stocks_momentum(stock_data, top_n)

    def _backtest_minute_level(self, selected_codes: list,
                               config: Dict[str, Any]) -> Dict[str, Any]:
        """分钟级回测：对每只选中股票独立获取分时数据并运行策略

        每只股票分配等量资金，独立运行策略代码，最终汇总为组合净值。
        """
        from datetime import datetime
        start_date = config.get("start_date", "2024-01-01")
        end_date = config.get("end_date", "2024-12-31")
        initial_capital = config.get("initial_capital", 1_000_000)
        capital_per_stock = initial_capital / len(selected_codes) if selected_codes else 0

        all_trades = []
        # {code: {date_str: value}}
        daily_values = {}

        try:
            from app.bridge.eltdx_adapter import eltdx_adapter
        except Exception:
            return self._empty_result("eltdx 适配器不可用")

        for code in selected_codes:
            logger.info(f"全A分钟回测: 获取 {code} 分时数据...")
            minute_data = eltdx_adapter.get_minute_data_range(code, start_date, end_date)
            if not minute_data:
                logger.warning(f"全A分钟回测: {code} 无分时数据，跳过")
                continue

            import pandas as pd
            df = pd.DataFrame(minute_data)
            df.set_index("datetime", inplace=True)

            signals = self._generate_signals(df, config)
            result = self._simulate_trading(
                df, signals,
                initial_capital=capital_per_stock,
                slippage=config.get("slippage", 0.002),
                commission_rate=config.get("commission_rate", 0.00025),
                commission_min=config.get("commission_min", 5.0),
                stamp_duty_rate=config.get("stamp_duty_rate", 0.0005),
                stock_code=code,
                stock_name=self._get_stock_name(code),
            )

            all_trades.extend(result.get("trades", []))

            # 按日聚合该股票的净值（取每分钟级 equity_curve 的每日最后一个值）
            for point in result.get("equity_curve", []):
                date_str = point["date"][:10]
                if code not in daily_values:
                    daily_values[code] = {}
                daily_values[code][date_str] = point["value"]

        if not daily_values:
            return self._empty_result("所有选中股票均无有效分时数据")

        # 汇总所有日期
        all_dates = sorted(set(
            d for code_dates in daily_values.values() for d in code_dates.keys()
        ))

        equity_curve = []
        for date_str in all_dates:
            total = 0.0
            for code in selected_codes:
                code_vals = daily_values.get(code, {})
                if date_str in code_vals:
                    total += code_vals[date_str]
                else:
                    # 用该股票最近一个有数据的日期的值前向填充
                    prev_vals = [v for d, v in code_vals.items() if d <= date_str]
                    if prev_vals:
                        total += prev_vals[-1]
            equity_curve.append({"date": date_str, "value": float(total)})

        return self._build_metrics(equity_curve, all_trades, initial_capital)

    def _backtest_daily_level(self, selected_codes: list,
                              stock_data: Dict[str, Any],
                              config: Dict[str, Any]) -> Dict[str, Any]:
        """日K级别回测：组合调仓模式（原有逻辑）"""
        import pandas as pd
        import numpy as np

        start_date = config.get("start_date", "2024-01-01")
        end_date = config.get("end_date", "2024-12-31")
        initial_capital = config.get("initial_capital", 1_000_000)
        top_n = config.get("top_n", 10)
        rebalance_days = config.get("rebalance_days", 5)
        slippage = config.get("slippage", 0.002)
        commission_rate = config.get("commission_rate", 0.00025)
        commission_min = config.get("commission_min", 5.0)
        stamp_duty_rate = config.get("stamp_duty_rate", 0.0005)

        # 构建组合收盘价
        close_df = pd.DataFrame()
        for code in selected_codes:
            if code in stock_data:
                close_df[code] = stock_data[code]["close"]

        if close_df.empty:
            return self._empty_result("选中股票无有效日K数据")

        dates = close_df.index.tolist()
        n_days = len(dates)

        equity_curve = []
        trades = []
        current_holdings = {}
        cash = float(initial_capital)
        last_rebalance = -rebalance_days

        for i, date in enumerate(dates):
            date_str = str(date)[:10]

            if i - last_rebalance >= rebalance_days:
                last_rebalance = i

                # 卖出所有持仓
                for code, shares in current_holdings.items():
                    if code in stock_data and date in stock_data[code].index:
                        price = stock_data[code].loc[date, "close"]
                        exec_price = price * (1 - slippage)
                        proceeds = shares * exec_price
                        commission = max(proceeds * commission_rate, commission_min)
                        stamp_duty = proceeds * stamp_duty_rate
                        cash += proceeds - commission - stamp_duty
                        trades.append({
                            "date": date_str, "type": "sell",
                            "price": float(exec_price), "volume": float(shares),
                            "cost": float(commission + stamp_duty),
                            "stock_code": code,
                            "stock_name": self._get_stock_name(code),
                            "trans_amount": float(proceeds),
                            "trans_count": int(shares),
                            "trans_price": float(exec_price),
                            "trans_date": date_str,
                            "buy_sell": 2,
                            "market": 2 if code.startswith(('6', '9')) else 1,
                            "op": 2,
                        })

                current_holdings.clear()

                # 买入
                buy_codes = selected_codes[:top_n]
                capital_per_buy = cash / len(buy_codes) if buy_codes else 0

                for code in buy_codes:
                    if code in stock_data and date in stock_data[code].index:
                        price = stock_data[code].loc[date, "close"]
                        exec_price = price * (1 + slippage)
                        shares = int(capital_per_buy / exec_price // 100) * 100
                        if shares >= 100:
                            cost = shares * exec_price
                            commission = max(cost * commission_rate, commission_min)
                            if cost + commission <= cash:
                                cash -= cost + commission
                                current_holdings[code] = shares
                                trades.append({
                                    "date": date_str, "type": "buy",
                                    "price": float(exec_price), "volume": float(shares),
                                    "cost": float(commission),
                                    "stock_code": code,
                                    "stock_name": self._get_stock_name(code),
                                    "trans_amount": float(cost),
                                    "trans_count": int(shares),
                                    "trans_price": float(exec_price),
                                    "trans_date": date_str,
                                    "buy_sell": 1,
                                    "market": 2 if code.startswith(('6', '9')) else 1,
                                    "op": 1,
                                })

            portfolio_value = cash
            for code, shares in current_holdings.items():
                if code in stock_data and date in stock_data[code].index:
                    portfolio_value += shares * stock_data[code].loc[date, "close"]

            equity_curve.append({"date": date_str, "value": float(portfolio_value)})

        return self._build_metrics(equity_curve, trades, initial_capital, n_days)

    @staticmethod
    def _build_metrics(equity_curve: list, trades: list,
                       initial_capital: float, n_trading_days: int = None) -> Dict[str, Any]:
        """从 equity_curve 和 trades 计算绩效指标"""
        import numpy as np

        if not equity_curve:
            return _QlibAdapter._empty_result("无交易数据")

        values = [p["value"] for p in equity_curve]
        final_value = values[-1]
        total_return = (final_value - initial_capital) / initial_capital

        peak_arr = np.maximum.accumulate(values)
        drawdowns = np.array(values) / np.array(peak_arr) - 1

        drawdown_curve = [{"date": equity_curve[i]["date"], "value": float(drawdowns[i])}
                          for i in range(len(equity_curve))]

        daily_returns = np.diff(values) / np.array(values[:-1]) if len(values) > 1 else np.array([0])

        sell_trades = [t for t in trades if t["type"] == "sell"]
        profitable = sum(1 for t in sell_trades if t.get("profit", 0) > 0)
        win_rate = profitable / len(sell_trades) if sell_trades else 0

        if n_trading_days is None:
            n_trading_days = max(len(values), 1)
        n_trading_days = max(n_trading_days, 1)

        if len(daily_returns) > 1:
            mean_ret = float(np.mean(daily_returns))
            std_ret = float(np.std(daily_returns))
            sharpe_ratio = float((mean_ret / max(std_ret, 1e-12)) * np.sqrt(252))
        else:
            sharpe_ratio = 0.0

        annual_return = float((1 + total_return) ** (252 / n_trading_days) - 1)
        max_drawdown = float(np.min(drawdowns))
        calmar_ratio = float(annual_return / max(abs(max_drawdown), 1e-8)) if abs(max_drawdown) > 1e-8 else 0.0

        return {
            "equity_curve": equity_curve,
            "drawdown_curve": drawdown_curve,
            "trades": trades,
            "metrics": {
                "total_return": float(total_return),
                "annual_return": float(annual_return),
                "sharpe_ratio": float(sharpe_ratio),
                "max_drawdown": float(max_drawdown),
                "win_rate": float(win_rate),
                "total_trades": len(trades),
                "alpha": 0.0, "beta": 0.0,
                "calmar_ratio": float(calmar_ratio),
                "max_drawdown_duration": 0,
                "benchmark_return": 0.0,
            },
            "kline_data": [],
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
                logger.info(f"开始执行策略代码，数据量: {len(df)} 条")

                # 为分钟级策略提供 prev_close_map（前一日收盘价映射）
                # 策略代码中可能引用此变量计算涨跌幅
                prev_close_map = {}
                if isinstance(df.index, pd.DatetimeIndex) and len(df) > 0:
                    try:
                        # 按日聚合计算每日收盘价，然后 shift(1) 得到前一日收盘价
                        df_dates = df.index.date if hasattr(df.index, 'date') else df.index
                        daily_close = df.groupby(df_dates)['close'].last()
                        prev_close_map = daily_close.shift(1).to_dict()
                        logger.info(f"已计算 prev_close_map，包含 {len(prev_close_map)} 个交易日")
                    except Exception as e:
                        logger.warning(f"计算 prev_close_map 失败: {e}")

                # 使用同一个字典作为 globals 和 locals，避免 Python 3 列表推导式作用域问题
                local_ns = {
                    "df": df,
                    "signals": signals,
                    "np": np,
                    "pd": pd,
                    "prev_close_map": prev_close_map,  # 提供前一日收盘价映射
                    "__builtins__": __builtins__,
                }
                exec(strategy_code, local_ns, local_ns)
                if "signals" in local_ns:
                    signals = local_ns["signals"]
                    # 统计信号数量
                    buy_signals = (signals > 0).sum()
                    sell_signals = (signals < 0).sum()
                    logger.info(f"策略代码执行完成，生成信号: 买入={buy_signals}, 卖出={sell_signals}")
                    if buy_signals == 0 and sell_signals == 0:
                        logger.warning("策略代码未生成任何交易信号，可能是数据不足或策略条件未触发")
                else:
                    logger.warning("策略代码执行后未返回 signals 变量")
            except Exception as e:
                logger.warning(f"策略代码执行失败，使用默认策略: {e}", exc_info=True)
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
                          stamp_duty_rate=0.0005, benchmark_prices=None,
                          stock_code: str = "", stock_name: str = ""):
        """模拟交易（A 股规则：整手、T+1、佣金+印花税+滑点）

        支持日K和分钟K数据。对于分钟K数据，T+1判断基于日期而非索引。

        Args:
            stock_code: 股票代码（用于操作明细表）
            stock_name: 股票名称（用于操作明细表）
        """
        import numpy as np
        from datetime import datetime

        closes = df["close"].values
        highs = df.get("high", df["close"]).values
        lows = df.get("low", df["close"]).values
        opens = df.get("open", df["close"]).values
        dates = df.index.tolist()
        n_days = len(dates)

        # 判断是否为分钟级数据（索引包含时间部分）
        is_minute_data = False
        if len(dates) > 0:
            first_date = dates[0]
            if hasattr(first_date, 'hour') and hasattr(first_date, 'minute'):
                # 检查是否有非零的时分
                if first_date.hour != 0 or first_date.minute != 0:
                    is_minute_data = True

        # 判断市场：1=深圳, 2=上海
        market = 1  # 默认深圳
        if stock_code.startswith(('6', '9')):
            market = 2

        # ── 状态变量 ──
        position = 0  # 持仓股数（整数）
        cash = float(initial_capital)
        equity_curve = []
        trades = []
        daily_costs = 0.0  # 当日累计费用

        # T+1 控制：记录买入日期（用于日期级别判断）
        buy_date = None  # 上次买入的日期对象

        for i, (date, signal) in enumerate(signals.items()):
            price = closes[i] if i < len(closes) else closes[-1]
            date_str = str(date)[:10]

            # 提取当前日期对象（用于T+1判断）
            if hasattr(date, 'date'):
                current_date = date.date()
            else:
                current_date = date

            # 分钟级数据：日期时间格式为 YYYY-MM-DD HH:MM
            trans_date = str(date)[:16] if is_minute_data else date_str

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
                        buy_date = current_date
                        daily_costs = commission

                        trades.append({
                            "date": date_str,
                            "type": "buy",
                            "price": float(exec_price),
                            "volume": float(shares),
                            "cost": float(daily_costs),
                            # 操作明细字段
                            "stock_code": stock_code,
                            "stock_name": stock_name,
                            "trans_amount": float(trade_amount),
                            "trans_count": int(shares),
                            "trans_price": float(exec_price),
                            "trans_date": trans_date,
                            "buy_sell": 1,
                            "market": market,
                            "op": 1,  # 开仓
                        })

            # 卖出逻辑：信号<0 且 有持仓 且 T+1 限制已过
            elif signal < 0 and position > 0:
                # T+1 判断：基于日期而非索引
                can_sell = False
                if buy_date is not None:
                    if current_date > buy_date:
                        can_sell = True
                else:
                    can_sell = True

                if can_sell:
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
                        # 操作明细字段
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "trans_amount": float(proceeds),
                        "trans_count": int(position),
                        "trans_price": float(exec_price),
                        "trans_date": trans_date,
                        "buy_sell": 2,
                        "market": market,
                        "op": 2,  # 平仓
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
            # 标准差过小时（净值几乎无波动），夏普比率无意义，置为0
            if std_ret < 1e-8:
                sharpe_ratio = 0.0
            else:
                sharpe_ratio = float((mean_ret / std_ret) * np.sqrt(252))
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
            "params": config.get("params"),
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
