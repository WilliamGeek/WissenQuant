"""a-stock-data 技能适配器 - 封装行情/信号/基本面等数据获取

基于 a-stock-data V3.0 技能的 7层28个HTTP端点，直连获取数据。
"""

import logging
from typing import Optional, Dict, Any, List
import requests
import pandas as pd
import urllib.request
import urllib.parse
import json as _json

logger = logging.getLogger(__name__)


class StockDataAdapter:
    """A股数据适配器 - 封装 a-stock-data 技能的所有数据端点"""

    # mootdx 和腾讯财经的端点基础参数
    TIMEOUT = 8  # 秒，快速失败，避免阻塞事件循环

    @staticmethod
    def get_kline(code: str, days: int = 365, freq: str = "daily", adjust: str = "none") -> List[Dict[str, Any]]:
        """获取K线数据

        通过 mootdx TCP 连接获取标准K线数据（OHLCV）。
        自动补齐市场后缀: 6xxxxx→SH, 0xxxxx/3xxxxx→SZ

        参数:
            code: 股票代码 (6位数字)
            days: 获取天数，默认365
            freq: 频率 daily/weekly/monthly
            adjust: 复权类型 - "none"(不复权) / "qfq"(前复权) / "hfq"(后复权)

        返回:
            [{date, open, close, high, low, volume, amount}, ...]
        """
        try:
            # 指数代码优先使用腾讯财经K线（mootdx 对指数支持不稳定）
            if code in INDEX_CODES:
                tencent_result = StockDataAdapter._fetch_index_kline_tencent(code, days)
                if tencent_result:
                    return tencent_result
                logger.warning(f"腾讯指数K线失败，尝试 mootdx: {code}")

            from mootdx.quotes import Quotes
            client = Quotes.factory(market="std", timeout=StockDataAdapter.TIMEOUT)

            # 根据代码自动判断市场
            if code.startswith(("6", "9")):
                market_code = f"{code[:6]}"
            elif code.startswith(("0", "3", "2")):
                market_code = f"{code[:6]}"
            else:
                market_code = code

            # 映射频率
            freq_map = {"daily": 9, "weekly": 5, "monthly": 6}
            ktype = freq_map.get(freq, 9)

            # 获取不复权数据（mootdx 的 adjust 参数在 offset 较大时会崩溃）
            df = client.bars(symbol=market_code, frequency=ktype, offset=min(days, 800))

            if df is None or df.empty:
                logger.warning(f"mootdx 返回空数据: {code}")
                return StockDataAdapter._mock_kline(days)

            results = []
            for idx, row in df.iterrows():
                results.append({
                    "date": str(row["date"])[:10] if "date" in df.columns else str(idx)[:10],
                    "open": float(row["open"]),
                    "close": float(row["close"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "volume": float(row["volume"]),
                    "amount": float(row["amount"]) if "amount" in df.columns and row["amount"] is not None
                              else float(row["volume"]) * float(row["close"]),
                })
            results = results[-days:]

            # 如果需要复权，通过 xdxr 数据自行计算
            if adjust in ("qfq", "hfq"):
                results = StockDataAdapter._apply_adjust(results, code, market_code, adjust, client)

            logger.info(
                f"K线数据获取成功: code={code}, adjust={adjust}, rows={len(results)}"
            )

            # 诊断日志：前3条和后3条价格，方便验证复权是否生效
            if results and adjust != "none":
                sample = results[:3] + results[-3:]
                prices = [(r["date"], r["close"]) for r in sample]
                logger.info(f"复权({adjust})价格采样: {prices}")

            return results
        except ImportError:
            logger.warning("mootdx 未安装，使用模拟K线数据")
            return StockDataAdapter._mock_kline(days)
        except Exception as e:
            logger.error(f"获取K线数据失败: {e}")
            return StockDataAdapter._mock_kline(days)

    @staticmethod
    def get_realtime_quote(codes: List[str]) -> List[Dict[str, Any]]:
        """获取实时行情 (腾讯财经 HTTPS)

        根据 a-stock-data V3.1 官方实践：
        - 使用 HTTPS + User-Agent 请求，稳定性远高于 HTTP
        - 指数代码 (000001/000300/399006) 与股票代码统一处理
        - 支持个股、指数、ETF 三种类型
        """
        results = []
        for code in codes:
            # 归一化代码
            raw = code.replace("sh", "").replace("sz", "").replace("bj", "").replace("SH", "").replace("SZ", "")

            # 判断市场前缀（a-stock-data 官方规则）
            if raw in INDEX_CODES:
                full_code = f"sh{raw}" if raw.startswith("000") else f"sz{raw}"
            elif raw.startswith(("6", "9")):
                full_code = f"sh{raw}"
            elif raw.startswith("8"):
                full_code = f"bj{raw}"
            else:
                # 0/3/2 开头的股票 + ETF (510050)
                full_code = f"sz{raw}"

            # 使用 HTTPS + 标准 User-Agent（a-stock-data 推荐方式）
            url = f"https://qt.gtimg.cn/q={full_code}"
            try:
                import urllib.request
                req = urllib.request.Request(url)
                req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
                resp = urllib.request.urlopen(req, timeout=StockDataAdapter.TIMEOUT)
                text = resp.read().decode("gbk")
            except Exception as e:
                logger.warning(f"腾讯行情请求失败 {full_code}: {e}")
                continue

            if "~" not in text:
                logger.warning(f"腾讯行情返回无效数据: {full_code}")
                continue

            fields = text.split('"')[1].split("~") if '"' in text else text.split("~")
            if len(fields) < 53:
                logger.warning(f"腾讯行情字段不足: {full_code} ({len(fields)} fields)")
                continue

            # 字段映射 (基于 a-stock-data V3.1 校准)
            results.append({
                "code": raw,
                "name": fields[1],
                "price": float(fields[3]) if fields[3] else 0,
                "change": float(fields[31]) if fields[31] else 0,
                "change_pct": float(fields[32]) if fields[32] else 0,
                "volume": float(fields[6]) if fields[6] else 0,
                "turnover": float(fields[37]) if fields[37] else 0,  # 成交额(万)
                "pe": float(fields[39]) if fields[39] else None,
                "pb": float(fields[46]) if len(fields) > 46 and fields[46] else None,
                "market_cap": float(fields[44]) if len(fields) > 44 and fields[44] else None,
            })

        # 全部失败时使用模拟数据
        if not results and codes:
            logger.warning("实时行情全部获取失败，使用模拟数据")
            return StockDataAdapter.get_realtime_quote_mock(codes)
        return results

    @staticmethod
    def get_northbound_flow(days: int = 30) -> List[Dict[str, Any]]:
        """获取北向资金流向 (东财 push2his HTTP)

        根据 a-stock-data V3.1：
        - 使用 push2his 接口，字段 f51=date, f52=net_flow
        - 单位转换：原始数据为元，转为亿元
        """
        try:
            url = "https://push2his.eastmoney.com/api/qt/kamt.kline/get"
            params = {
                "fields1": "f1,f2,f3,f4",
                "fields2": "f51,f52",
                "klt": "101",  # 日线
                "lmt": str(days),
                "ut": "b2884a393a59ad64002292a3e90d46a5",
            }
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://quote.eastmoney.com/",
            }
            import urllib.request
            import json as _json
            import urllib.parse

            query = urllib.parse.urlencode(params)
            full_url = f"{url}?{query}"
            req = urllib.request.Request(full_url, headers=headers)
            resp = urllib.request.urlopen(req, timeout=StockDataAdapter.TIMEOUT)
            text = resp.read().decode("utf-8")
            data = _json.loads(text)

            if data.get("data") and data["data"].get("klineInfos"):
                result = []
                for item in data["data"]["klineInfos"]:
                    parts = item.split(",")
                    result.append({
                        "date": parts[0],
                        "net_flow": float(parts[1]) / 1e8 if len(parts) > 1 and parts[1] else 0,
                    })
                return result
            logger.warning("北向资金 API 返回空数据，使用模拟数据")
            return StockDataAdapter._mock_northbound_flow(days)
        except Exception as e:
            logger.error(f"获取北向资金失败: {e}")
            return StockDataAdapter._mock_northbound_flow(days)

    @staticmethod
    def _mock_northbound_flow(days: int = 30) -> List[Dict[str, Any]]:
        """模拟北向资金数据（固定种子，保证一致性）"""
        import numpy as np
        from datetime import datetime, timedelta
        rng = np.random.default_rng(seed=42)
        results = []
        for i in range(days):
            d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            results.append({
                "date": d,
                "net_flow": float(rng.uniform(-2e9, 2e9)),
            })
        return results

    @staticmethod
    def get_stock_history(stock_code: str, start_date: str, end_date: str, freq: str = "daily", adjust: str = "qfq") -> Optional[pd.DataFrame]:
        """获取股票历史数据 (DataFrame 格式，供降级引擎使用)"""
        try:
            # 将 start_date 和 end_date 转换为天数
            from datetime import datetime
            sd = datetime.strptime(start_date, "%Y-%m-%d")
            ed = datetime.strptime(end_date, "%Y-%m-%d")
            days = (ed - sd).days + 1
            kline = StockDataAdapter.get_kline(stock_code, days=max(days, 60), freq=freq, adjust=adjust)
            if not kline:
                return None
            df = pd.DataFrame(kline)
            df["date"] = pd.to_datetime(df["date"])
            df.set_index("date", inplace=True)
            return df
        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            return None

    @staticmethod
    def get_realtime_quote_mock(codes: List[str]) -> List[Dict[str, Any]]:
        """模拟实时行情数据 (开发阶段降级，固定种子保证一致性)"""
        import numpy as np
        rng = np.random.default_rng(seed=42)
        results = []
        for code in codes:
            price = rng.uniform(20, 200)
            change = rng.uniform(-5, 5)
            results.append({
                "code": code,
                "name": f"股票{code}",
                "price": round(price, 2),
                "change": round(change, 2),
                "change_pct": round(change / max(price, 1) * 100, 2),
                "volume": int(rng.uniform(1e6, 1e8)),
                "turnover": round(rng.uniform(1e8, 1e10) / 1e8, 2),
                "pe": round(rng.uniform(10, 50), 2),
                "pb": round(rng.uniform(1, 10), 2),
                "market_cap": round(rng.uniform(1e10, 1e12) / 1e8, 2),
            })
        return results

    @staticmethod
    def search_stock(keyword: str) -> List[Dict[str, str]]:
        """搜索股票 (腾讯财经 HTTPS + User-Agent)
        返回格式: v_hint="sh~603006~联明股份~lmgf~GP-A"
        """
        try:
            url = f"https://smartbox.gtimg.cn/s3/?q={urllib.parse.quote(keyword)}&t=all&count=20"
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            resp = urllib.request.urlopen(req, timeout=StockDataAdapter.TIMEOUT)
            text = resp.read().decode("gbk")

            results = []
            for line in text.split("\n"):
                line = line.strip()
                if "=" not in line:
                    continue
                # 提取引号内的内容
                content = line.split("=", 1)[1].strip().strip('"')
                if "~" not in content:
                    continue
                parts = content.split("~")
                # 格式: [市场, 代码, 名称, 拼音, 类型]
                if len(parts) >= 3:
                    code = parts[1][:6]  # 取6位代码
                    # 解码转义的Unicode字符
                    name = parts[2].encode("utf-8").decode("unicode_escape")
                    if code.isdigit() and len(code) >= 6:
                        results.append({"code": code, "name": name})
            return results[:20]
        except Exception as e:
            logger.error(f"搜索股票失败: {e}")
            # 返回模拟搜索结果
            return [{"code": keyword.ljust(6, "0")[:6], "name": f"搜索:{keyword}"}] if keyword else []

    @staticmethod
    def _fetch_index_kline_tencent(code: str, days: int = 365):
        """通过腾讯财经API获取指数K线数据

        mootdx 主要面向个股，指数K线数据不稳定，此方法作为专用降级方案。
        腾讯财经 K 线接口: web.ifzq.gtimg.cn

        参数:
            code: 指数代码 (6位数字, 如 000001)
            days: 获取天数

        返回:
            [{date, open, close, high, low, volume, amount(元)}, ...]
            失败返回 None
        """
        # 确定市场前缀
        prefix = "sh" if code.startswith("000") else "sz"
        full_code = f"{prefix}{code}"

        url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={full_code},day,,,{days},qfq"
        try:
            import urllib.request
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            resp = urllib.request.urlopen(req, timeout=StockDataAdapter.TIMEOUT)
            data = _json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            logger.warning(f"腾讯指数K线请求失败 {full_code}: {e}")
            return None

        try:
            # 响应结构: data[full_code]["day"] 或 data[full_code]["qfqday"]
            code_data = data.get(full_code, {})
            day_data = code_data.get("day") or code_data.get("qfqday") or []

            if not day_data:
                logger.warning(f"腾讯指数K线无日线数据: {full_code}")
                return None

            results = []
            for row in day_data[-days:]:
                # row format: [date, open, close, high, low, volume]
                # 某些版本可能包含 amount 在 row[5] 之后
                if len(row) < 5:
                    continue
                try:
                    date_str = str(row[0])
                    open_p = float(row[1])
                    close_p = float(row[2])
                    high_p = float(row[3])
                    low_p = float(row[4])
                    volume = float(row[5]) if len(row) > 5 else 0
                    # 成交额可能需要计算
                    amount = volume * close_p
                    results.append({
                        "date": date_str,
                        "open": round(open_p, 2),
                        "close": round(close_p, 2),
                        "high": round(high_p, 2),
                        "low": round(low_p, 2),
                        "volume": int(volume),
                        "amount": amount,
                    })
                except (ValueError, IndexError):
                    continue

            if results:
                logger.info(f"腾讯指数K线获取成功: {full_code}, {len(results)}条")
                return results
            return None
        except Exception as e:
            logger.error(f"腾讯指数K线解析失败 {full_code}: {e}")
            return None

    @staticmethod
    def _mock_kline(days: int = 365) -> List[Dict[str, Any]]:
        """生成模拟K线数据 (开发阶段)"""
        import numpy as np
        np.random.seed(123)

        price = 50.0
        results = []
        for i in range(days, 0, -1):
            change = np.random.normal(0.0002, 0.018)
            price *= (1 + change)
            high = price * (1 + abs(np.random.normal(0, 0.01)))
            low = price * (1 - abs(np.random.normal(0, 0.01)))
            open_p = low + np.random.random() * (high - low)

            import datetime
            d = datetime.date.today() - datetime.timedelta(days=i)
            if d.weekday() >= 5:
                continue

            results.append({
                "date": d.isoformat(),
                "open": round(float(open_p), 2),
                "close": round(float(price), 2),
                "high": round(float(high), 2),
                "low": round(float(low), 2),
                "volume": int(abs(np.random.normal(5000000, 2000000))),
                "amount": int(abs(np.random.normal(5000000, 2000000)) * price),
            })
        return results

    @staticmethod
    def _apply_adjust(
        results: List[Dict[str, Any]],
        code: str,
        market_code: str,
        adjust: str,
        client,
    ) -> List[Dict[str, Any]]:
        """通过 xdxr 除权数据自行计算复权价格

        前复权(qfq): 以最新价为基准，历史价格按比例折算
        后复权(hfq): 以首发价为基准，后续价格按比例推算
        """
        try:
            xdxr_df = client.xdxr(symbol=market_code)
            if xdxr_df is None or xdxr_df.empty:
                logger.warning(f"xdxr 返回空数据: {code}，跳过复权")
                return results

            # 解析除权事件 (category=1: 除权除息日)
            xdxr_records = []
            for _, row in xdxr_df.iterrows():
                cat = row.get("category", 0)
                if cat == 1:
                    date_str = str(row.get("date", ""))[:10]
                    if not date_str:
                        continue
                    songzhuangu = float(row.get("songzhuangu", 0) or 0) / 10.0
                    peigu = float(row.get("peigu", 0) or 0) / 10.0
                    peigujia = float(row.get("peigujia", 0) or 0)
                    fenhong = float(row.get("fenhong", 0) or 0) / 10.0
                    xdxr_records.append({
                        "date": date_str,
                        "songzhuangu": songzhuangu,
                        "peigu": peigu,
                        "peigujia": peigujia,
                        "fenhong": fenhong,
                    })

            if not xdxr_records:
                logger.info(f"无除权事件: {code}")
                return results

            xdxr_records.sort(key=lambda x: x["date"])
            price_map = {r["date"]: r["close"] for r in results}

            # 计算每个除权日的单日复权因子
            # theoretical_ex = (pre_close - 分红 + 配股价×配股比例) / (1 + 送转股比例 + 配股比例)
            # factor = actual_ex_close / theoretical_ex
            xd_factors = []  # [(date, factor), ...]
            for rec in xdxr_records:
                ex_date = rec["date"]
                # 找除权日前一天的收盘价
                pre_close = None
                for r in reversed(results):
                    if r["date"] < ex_date:
                        pre_close = r["close"]
                        break
                ex_close = price_map.get(ex_date)

                if pre_close and ex_close and pre_close > 0:
                    theoretical_ex = (
                        pre_close - rec["fenhong"] + rec["peigujia"] * rec["peigu"]
                    ) / (1 + rec["songzhuangu"] + rec["peigu"])
                    if theoretical_ex > 0:
                        day_factor = ex_close / theoretical_ex
                        xd_factors.append((ex_date, day_factor))

            if not xd_factors:
                return results

            # 应用复权因子
            for r in results:
                rd = r["date"]
                cumulative = 1.0
                if adjust == "qfq":
                    # 前复权: 累积所有在该日期之后的除权因子
                    for xd_date, factor in xd_factors:
                        if rd < xd_date:
                            cumulative *= factor
                elif adjust == "hfq":
                    # 后复权: 累积所有在该日期及之前的除权因子的倒数
                    for xd_date, factor in xd_factors:
                        if rd >= xd_date:
                            cumulative *= (1.0 / factor)

                r["open"] = round(r["open"] * cumulative, 2)
                r["close"] = round(r["close"] * cumulative, 2)
                r["high"] = round(r["high"] * cumulative, 2)
                r["low"] = round(r["low"] * cumulative, 2)

            logger.info(f"复权计算完成: {code}, adjust={adjust}, xdxr_events={len(xdxr_records)}")

        except Exception as e:
            logger.warning(f"复权计算失败: {code}, error={e}，返回不复权数据")

        return results


INDEX_CODES = {
    # 上海指数
    "000001", "000002", "000003", "000004", "000005", "000006", "000007", "000008",
    "000009", "000010", "000011", "000012", "000013", "000015", "000016",
    "000300", "000688", "000852", "000905", "000922",
    # 深圳指数
    "399001", "399005", "399006", "399016", "399102", "399106", "399107", "399108",
    "399303", "399306", "399330", "399377", "399550", "399606", "399608",
    "399678", "399903", "399905", "399967", "399975", "399986", "399997",
    "399998",
}

# 全局单例
stock_data_adapter = StockDataAdapter()