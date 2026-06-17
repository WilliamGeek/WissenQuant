"""增强因子模块 - 整合 a-stock-data V3.2 新数据源

为回测和模型训练提供基本面、资金面、情绪面因子。
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

import requests
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


class EnhancedFactorService:
    """增强因子服务 - 提供多维度因子数据"""

    # ──────────────────────────────────────────────────────────
    # 基本面因子
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def get_fundamental_factors(code: str) -> Dict[str, Any]:
        """获取基本面因子

        返回:
            {
                "roe": ROE(%),
                "roa": ROA(%),
                "gross_margin": 毛利率(%),
                "net_margin": 净利率(%),
                "debt_ratio": 资产负债率(%),
                "revenue_yoy": 营收同比增长率(%),
                "profit_yoy": 净利润同比增长率(%),
                "pe_ttm": 动态市盈率,
                "pb": 市净率,
                "peg": PEG比率,
            }
        """
        try:
            import akshare as ak
        except ImportError:
            logger.warning("akshare 未安装，无法获取基本面因子")
            return {}

        prefix = "SH" if code.startswith(("6", "9")) else "SZ"
        symbol = f"{prefix}{code}"
        result = {}

        # 财务指标
        try:
            fi = ak.stock_financial_analysis_indicator(symbol=code)
            if not fi.empty:
                latest = fi.iloc[0]
                result["roe"] = float(latest.get("加权净资产收益率(%)", 0) or 0)
                result["roa"] = float(latest.get("总资产报酬率(%)", 0) or 0)
                result["gross_margin"] = float(latest.get("销售毛利率(%)", 0) or 0)
                result["net_margin"] = float(latest.get("销售净利率(%)", 0) or 0)
                result["debt_ratio"] = float(latest.get("资产负债率(%)", 0) or 0)
                result["revenue_yoy"] = float(latest.get("营业收入同比增长率(%)", 0) or 0)
                result["profit_yoy"] = float(latest.get("净利润同比增长率(%)", 0) or 0)
        except Exception as e:
            logger.warning(f"财务指标获取失败 {code}: {e}")

        # 实时行情获取 PE/PB
        try:
            from app.bridge.stock_data_adapter import StockDataAdapter
            quotes = StockDataAdapter.get_realtime_quote([code])
            if quotes:
                q = quotes[0]
                result["pe_ttm"] = q.get("pe", 0) or 0
                result["pb"] = q.get("pb", 0) or 0

                # 计算 PEG
                if result.get("pe_ttm") and result.get("profit_yoy") and result["profit_yoy"] > 0:
                    result["peg"] = result["pe_ttm"] / result["profit_yoy"]
        except Exception as e:
            logger.warning(f"行情数据获取失败 {code}: {e}")

        return result

    # ──────────────────────────────────────────────────────────
    # 资金面因子
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def get_fund_flow_factors(code: str, days: int = 120) -> Dict[str, Any]:
        """获取资金面因子

        返回:
            {
                "main_net_5d": 5日主力净流入(万元),
                "main_net_20d": 20日主力净流入(万元),
                "main_net_120d": 120日主力净流入(万元),
                "main_net_ratio": 主力净流入占比(%),
                "super_net_ratio": 超大单净流入占比(%),
                "large_net_ratio": 大单净流入占比(%),
            }
        """
        result = {}

        # 获取120日资金流数据
        fund_flow_data = EnhancedFactorService._get_stock_fund_flow_120d(code)
        if not fund_flow_data:
            return result

        df = pd.DataFrame(fund_flow_data)
        if df.empty:
            return result

        # 计算各周期主力净流入
        if len(df) >= 5:
            result["main_net_5d"] = round(df["main_net"].tail(5).sum() / 10000, 2)
        if len(df) >= 20:
            result["main_net_20d"] = round(df["main_net"].tail(20).sum() / 10000, 2)
        if len(df) >= 120:
            result["main_net_120d"] = round(df["main_net"].tail(120).sum() / 10000, 2)

        # 计算资金流占比
        total_main = df["main_net"].sum()
        total_amount = abs(df["main_net"]).sum()
        if total_amount > 0:
            result["main_net_ratio"] = round(total_main / total_amount * 100, 2)

        # 超大单/大单占比
        total_super = df["super_net"].sum()
        total_large = df["large_net"].sum()
        if total_amount > 0:
            result["super_net_ratio"] = round(total_super / total_amount * 100, 2)
            result["large_net_ratio"] = round(total_large / total_amount * 100, 2)

        return result

    @staticmethod
    def _get_stock_fund_flow_120d(code: str) -> List[Dict]:
        """获取个股120日资金流数据"""
        market_code = 1 if code.startswith("6") else 0
        url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
        params = {
            "secid": f"{market_code}.{code}",
            "fields1": "f1,f2,f3,f7",
            "fields2": "f51,f52,f53,f54,f55,f56,f57",
            "lmt": "120",
        }
        headers = {"User-Agent": UA, "Referer": "https://quote.eastmoney.com/"}
        try:
            r = requests.get(url, params=params, headers=headers, timeout=15)
            klines = r.json().get("data", {}).get("klines", [])
        except Exception as e:
            logger.warning(f"push2his 120日资金流请求失败: {e}")
            return []

        rows = []
        for line in klines:
            parts = line.split(",")
            if len(parts) >= 7:
                rows.append({
                    "date": parts[0],
                    "main_net": float(parts[1]) if parts[1] != "-" else 0,
                    "small_net": float(parts[2]) if parts[2] != "-" else 0,
                    "mid_net": float(parts[3]) if parts[3] != "-" else 0,
                    "large_net": float(parts[4]) if parts[4] != "-" else 0,
                    "super_net": float(parts[5]) if parts[5] != "-" else 0,
                })
        return rows

    # ──────────────────────────────────────────────────────────
    # 情绪面因子
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def get_sentiment_factors(code: str) -> Dict[str, Any]:
        """获取情绪面因子

        返回:
            {
                "margin_balance_change": 融资余额变化率(%),
                "analyst_rating": 分析师评级(1-5, 5=强烈买入),
                "eps_surprise": EPS预期差(%),
            }
        """
        result = {}

        # 融资融券数据
        try:
            margin_data = EnhancedFactorService._get_margin_trading(code, days=30)
            if margin_data and len(margin_data) >= 2:
                latest = margin_data[0]
                prev = margin_data[-1]
                if prev.get("rzye") and prev["rzye"] > 0:
                    change_rate = (latest.get("rzye", 0) - prev["rzye"]) / prev["rzye"] * 100
                    result["margin_balance_change"] = round(change_rate, 2)
        except Exception as e:
            logger.warning(f"融资融券数据获取失败 {code}: {e}")

        # 研报评级
        try:
            reports = EnhancedFactorService._get_stock_reports(code, max_pages=1)
            if reports:
                # 评级映射
                rating_map = {
                    "买入": 5, "强烈推荐": 5, "推荐": 4, "增持": 4,
                    "中性": 3, "持有": 3, "减持": 2, "卖出": 1,
                }
                ratings = [rating_map.get(r.get("rating", ""), 3) for r in reports if r.get("rating")]
                if ratings:
                    result["analyst_rating"] = round(np.mean(ratings), 2)

                # EPS预期差
                eps_predictions = [r.get("eps_this_year") for r in reports if r.get("eps_this_year")]
                if eps_predictions:
                    avg_eps = np.mean(eps_predictions)
                    # 获取实际EPS（从财务指标）
                    fundamental = EnhancedFactorService.get_fundamental_factors(code)
                    if fundamental.get("roe") and fundamental.get("pb"):
                        # 估算实际EPS = PB * ROE / 100
                        estimated_eps = fundamental["pb"] * fundamental["roe"] / 100
                        if estimated_eps > 0:
                            result["eps_surprise"] = round((avg_eps - estimated_eps) / estimated_eps * 100, 2)
        except Exception as e:
            logger.warning(f"研报数据获取失败 {code}: {e}")

        return result

    @staticmethod
    def _get_margin_trading(code: str, days: int = 30) -> List[Dict]:
        """获取个股融资融券数据"""
        from datetime import datetime, timedelta
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        params = {
            "reportName": "RPTA_WEB_RZRQ_GGMX",
            "columns": "ALL",
            "filter": f'(SCODE="{code}")(DATE>=\'{start_date}\')(DATE<=\'{end_date}\')',
            "pageNumber": "1",
            "pageSize": str(days),
            "sortColumns": "DATE",
            "sortTypes": "-1",
            "source": "WEB",
            "client": "WEB",
        }
        headers = {"User-Agent": UA, "Referer": "https://data.eastmoney.com/"}
        try:
            r = requests.get(url, params=params, headers=headers, timeout=15)
            data = r.json().get("result", {}).get("data", [])
        except Exception as e:
            logger.warning(f"融资融券请求失败 {code}: {e}")
            return []

        result = []
        for row in data:
            result.append({
                "date": str(row.get("DATE", ""))[:10],
                "rzye": float(row.get("RZYE") or 0) / 10000,  # 元→万元
            })
        return result

    @staticmethod
    def _get_stock_reports(code: str, max_pages: int = 1) -> List[Dict]:
        """获取个股研报列表"""
        url = "https://reportapi.eastmoney.com/report/list"
        session = requests.Session()
        session.headers.update({"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})

        all_records = []
        for page in range(1, max_pages + 1):
            params = {
                "industryCode": "*", "pageSize": "20", "industry": "*",
                "rating": "*", "ratingChange": "*",
                "beginTime": "2024-01-01", "endTime": "2030-01-01",
                "pageNo": str(page), "fields": "", "qType": "0",
                "orgCode": "", "code": code, "rcode": "",
            }
            try:
                r = session.get(url, params=params, timeout=30)
                d = r.json()
                rows = d.get("data") or []
                if not rows:
                    break
                for row in rows:
                    all_records.append({
                        "title": row.get("title", ""),
                        "rating": row.get("emRatingName", ""),
                        "eps_this_year": row.get("predictThisYearEps"),
                        "eps_next_year": row.get("predictNextYearEps"),
                    })
            except Exception as e:
                logger.warning(f"研报获取失败 {code}: {e}")
                break

        return all_records

    # ──────────────────────────────────────────────────────────
    # 综合因子计算
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def get_all_factors(code: str) -> Dict[str, Any]:
        """获取所有增强因子

        返回综合因子字典，包含:
        - 基本面因子: roe, roa, gross_margin, net_margin, debt_ratio, revenue_yoy, profit_yoy, pe_ttm, pb, peg
        - 资金面因子: main_net_5d, main_net_20d, main_net_120d, main_net_ratio
        - 情绪面因子: margin_balance_change, analyst_rating, eps_surprise
        """
        result = {}

        # 基本面因子
        fundamental = EnhancedFactorService.get_fundamental_factors(code)
        result.update(fundamental)

        # 资金面因子
        fund_flow = EnhancedFactorService.get_fund_flow_factors(code)
        result.update(fund_flow)

        # 情绪面因子
        sentiment = EnhancedFactorService.get_sentiment_factors(code)
        result.update(sentiment)

        return result

    # ──────────────────────────────────────────────────────────
    # 因子预处理（供模型训练使用）
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def preprocess_factors_for_training(
        codes: List[str],
        target_col: str = "future_return_5d",
    ) -> Optional[pd.DataFrame]:
        """预处理因子数据供模型训练

        Args:
            codes: 股票代码列表
            target_col: 目标列名（未来收益率）

        Returns:
            DataFrame，每行一个股票，列为各因子 + 目标变量
        """
        rows = []
        for code in codes:
            try:
                factors = EnhancedFactorService.get_all_factors(code)
                if factors:
                    factors["code"] = code
                    rows.append(factors)
            except Exception as e:
                logger.warning(f"因子获取失败 {code}: {e}")
                continue

        if not rows:
            return None

        df = pd.DataFrame(rows)
        return df


# 全局单例
enhanced_factor_service = EnhancedFactorService()
