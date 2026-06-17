"""市场数据 API 路由 (基于 a-stock-data 技能 V3.2 + LRU缓存)"""

import asyncio
import logging
import time
import urllib.request
import json
import re
import uuid
from datetime import datetime, date as _date, timedelta
from typing import Optional, Callable, Any

import requests
import pandas as pd
from fastapi import APIRouter, Query, HTTPException, Depends
from fastapi.concurrency import run_in_threadpool

from app.utils.cache import market_cache, quote_cache, data_cache
from app.api.auth_deps import require_auth

logger = logging.getLogger(__name__)
router = APIRouter()


# ──────────────────────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────────────────────


def _retry_with_backoff(
    func: Callable, *args, fallback: Any = None, max_retries: int = 2, delay: float = 1.0, **kwargs
) -> Any:
    """带退避重试的包装器"""
    for attempt in range(max_retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            error_msg = str(e)
            if attempt < max_retries:
                logger.warning(
                    f"请求失败 (尝试 {attempt + 1}/{max_retries + 1}): {error_msg}，{delay}s 后重试..."
                )
                time.sleep(delay)
                delay *= 1.5
            else:
                logger.error(
                    f"请求失败，已重试 {max_retries} 次: {error_msg}"
                )
                return fallback


# ──────────────────────────────────────────────────────────
# Helper 函数（复用 a-stock-data 技能的底层调用）
# ──────────────────────────────────────────────────────────

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
DATACENTER_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
TENCENT_KLINE_URL = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
TENCENT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://gu.qq.com/",
}


def _tencent_index_code(code: str) -> str:
    """将6位指数代码转换为腾讯格式
    
    规则：
    - 沪市指数(000xxx) → sh{code}
    - 深证指数(399xxx) → sz{code}
    """
    if code[:3] == "000":
        return f"sh{code}"
    if code[:3] == "399":
        return f"sz{code}"
    if code[0] in ("6", "9"):
        return f"sh{code}"
    return f"sz{code}"


def _fetch_index_kline_tencent(code: str, days: int = 90):
    """通过腾讯财经 API 获取指定指数的日K线数据
    
    Args:
        code: 6位指数代码
        days: 获取最近多少天的数据
        
    Returns:
        K线数据列表 [{date, open, close, high, low, volume, amount}, ...] 或 None
    """
    tencent_code = _tencent_index_code(code)
    
    params = {
        "_var": "kline_dayqfq",
        "param": f"{tencent_code},day,,,{days},qfq",
    }
    
    try:
        resp = requests.get(TENCENT_KLINE_URL, headers=TENCENT_HEADERS, params=params, timeout=10)
        resp.raise_for_status()
        text = resp.text
        
        if "=" not in text:
            logger.debug(f"腾讯API响应格式异常: {code}")
            return None
        
        json_str = text.split("=", 1)[1]
        data = json.loads(json_str)
        kline_data = data.get("data", {}).get(tencent_code, {})
        klines = kline_data.get("day", [])
        
        if not klines:
            logger.debug(f"腾讯API返回空数据: {code}")
            return None
        
        result = []
        for kline in klines:
            if len(kline) < 6:
                continue
            result.append({
                "date": kline[0],
                "open": float(kline[1]),
                "close": float(kline[2]),
                "high": float(kline[3]),
                "low": float(kline[4]),
                "volume": float(kline[5]),
                "amount": float(kline[6]) if len(kline) > 6 else float(kline[5]) * float(kline[2]),
            })
        return result
    except Exception as e:
        logger.warning(f"获取指数 {code} K线数据失败: {e}")
        return None


def _get_index_historical_quotes(target_date: str) -> list[dict]:
    """获取指定日期的历史指数行情
    
    通过腾讯财经 API 获取主要指数的日K线数据，提取目标日期的收盘价
    腾讯API稳定且正确区分指数和股票代码
    
    Args:
        target_date: 目标日期 YYYY-MM-DD
    """
    index_list = [
        ("000001", "上证指数"),
        ("000300", "沪深300"),
        ("000688", "科创50"),
        ("000905", "中证500"),
        ("000852", "中证1000"),
        ("399001", "深证成指"),
        ("399006", "创业板指"),
    ]
    
    result = []
    for code, name in index_list:
        try:
            klines = _fetch_index_kline_tencent(code, days=90)
            if not klines:
                logger.debug(f"指数 {code} 无K线数据")
                continue
            
            # 查找目标日期的数据
            target_kline = None
            target_idx = -1
            for i, kline in enumerate(klines):
                if kline["date"] == target_date:
                    target_kline = kline
                    target_idx = i
                    break
            
            if not target_kline:
                logger.debug(f"指数 {code} 在 {target_date} 无交易数据")
                continue
            
            # 获取前一日收盘价用于计算涨跌幅
            prev_close = 0
            if target_idx > 0:
                prev_close = klines[target_idx - 1]["close"]
            elif target_idx == 0 and len(klines) > 1:
                prev_close = target_kline["close"]
            
            change_amt = round(target_kline["close"] - prev_close, 2) if prev_close else 0
            change_pct = round((change_amt / prev_close * 100), 2) if prev_close else 0
            
            result.append({
                "code": code,
                "name": name,
                "price": round(target_kline["close"], 2),
                "change_pct": change_pct,
                "change_amt": change_amt,
                "open": round(target_kline["open"], 2),
                "high": round(target_kline["high"], 2),
                "low": round(target_kline["low"], 2),
                "last_close": round(prev_close, 2),
                "amount_wan": round(target_kline["amount"] / 10000, 2) if target_kline.get("amount") else 0,
                "pe_ttm": 0,
                "pb": 0,
            })
        except Exception as e:
            logger.warning(f"获取指数 {code} 历史数据失败: {e}")
            continue
    
    return result


def _get_prefix(code: str) -> str:
    """6位代码 → 市场前缀
    
    指数特殊处理：000001=上证指数(sh), 000300=沪深300(sh), 000688=科创50(sh),
    000905=中证500(sh), 000852=中证1000(sh), 000922=中证红利(sh)
    399001=深证成指(sz), 399006=创业板指(sz)
    6/9开头=sh, 8开头=bj, 其余(含ETF 510050)=sz
    """
    # 特殊指数代码
    sh_index_codes = {"000001", "000300", "000688", "000905", "000852", "000922"}
    sz_index_codes = {"399001", "399006", "399005"}
    
    if code in sh_index_codes:
        return "sh"
    if code in sz_index_codes:
        return "sz"
    if code.startswith(("6", "9")):
        return "sh"
    elif code.startswith("8"):
        return "bj"
    else:
        return "sz"


def tencent_quote(codes: list[str]) -> dict[str, dict]:
    """批量拉取腾讯财经实时行情（个股/指数/ETF）"""
    prefixed = []
    for c in codes:
        prefix = _get_prefix(c)
        prefixed.append(f"{prefix}{c}")

    url = "https://qt.gtimg.cn/q=" + ",".join(prefixed)
    req = urllib.request.Request(url)
    req.add_header("User-Agent", UA)
    resp = urllib.request.urlopen(req, timeout=10)
    data = resp.read().decode("gbk")

    result = {}
    for line in data.strip().split(";"):
        if not line.strip() or "=" not in line or '"' not in line:
            continue
        key = line.split("=")[0].split("_")[-1]
        vals = line.split('"')[1].split("~")
        if len(vals) < 53:
            continue
        code = key[2:]
        result[code] = {
            "name": vals[1],
            "price": float(vals[3]) if vals[3] else 0,
            "last_close": float(vals[4]) if vals[4] else 0,
            "open": float(vals[5]) if vals[5] else 0,
            "change_amt": float(vals[31]) if vals[31] else 0,
            "change_pct": float(vals[32]) if vals[32] else 0,
            "high": float(vals[33]) if vals[33] else 0,
            "low": float(vals[34]) if vals[34] else 0,
            "amount_wan": float(vals[37]) if vals[37] else 0,
            "turnover_pct": float(vals[38]) if vals[38] else 0,
            "pe_ttm": float(vals[39]) if vals[39] else 0,
            "amplitude_pct": float(vals[43]) if vals[43] else 0,
            "mcap_yi": float(vals[44]) if vals[44] else 0,
            "float_mcap_yi": float(vals[45]) if vals[45] else 0,
            "pb": float(vals[46]) if vals[46] else 0,
            "limit_up": float(vals[47]) if vals[47] else 0,
            "limit_down": float(vals[48]) if vals[48] else 0,
            "vol_ratio": float(vals[49]) if vals[49] else 0,
        }
    return result


def _get_index_quotes() -> list[dict]:
    """拉取 7 个核心指数 + 成交额"""
    codes = ["000001", "000300", "000688", "000905", "000852", "399001", "399006"]
    quotes = tencent_quote(codes)

    name_map = {
        "000001": "上证指数",
        "000300": "沪深300",
        "000688": "科创50",
        "000905": "中证500",
        "000852": "中证1000",
        "399001": "深证成指",
        "399006": "创业板指",
    }

    result = []
    for c in codes:
        q = quotes.get(c)
        if not q:
            continue
        result.append({
            "code": c,
            "name": name_map.get(c, c),
            "price": q["price"],
            "change_pct": q["change_pct"],
            "change_amt": q["change_amt"],
            "open": q["open"],
            "high": q["high"],
            "low": q["low"],
            "last_close": q["last_close"],
            "amount_wan": q["amount_wan"],
            "pe_ttm": q["pe_ttm"],
            "pb": q["pb"],
        })
    return result


# 市场成交额统计（push2 被屏蔽，使用腾讯财经指数数据替代）
def _get_market_turnover() -> dict:
    """获取全市场成交额统计（沪深京）"""
    try:
        # 使用腾讯财经获取主要指数行情（含成交额）
        codes = ["000001", "399001"]
        quotes = tencent_quote(codes)
        
        sh_quote = quotes.get("000001", {})
        sz_quote = quotes.get("399001", {})
        
        sh_amount = sh_quote.get("amount_wan", 0) / 10000  # 万元→亿元
        sz_amount = sz_quote.get("amount_wan", 0) / 10000
        
        return {
            "sh_amount_yi": round(sh_amount, 2),
            "sz_amount_yi": round(sz_amount, 2),
            "total_amount_yi": round(sh_amount + sz_amount, 2),
        }
    except Exception as e:
        logger.warning(f"获取成交额统计失败: {e}")
    return {"sh_amount_yi": 0, "sz_amount_yi": 0, "total_amount_yi": 0}


# 市场宽度统计（涨跌家数，push2 被屏蔽后使用腾讯财经 Board API 板块数据汇总）
def _get_market_breadth() -> dict:
    """通过腾讯财经 Board API 获取市场宽度（上涨/下跌/平盘家数汇总）"""
    try:
        data = _fetch_tencent_board()
        fundflow = data.get("fundflow", {})
        
        # 从板块数据汇总涨跌家数
        total_up = 0
        total_stocks = 0
        
        for section_key in ["top", "bottom"]:
            items = fundflow.get("plate", {}).get(section_key, [])
            for item in items:
                zgb = item.get("zgb", "0/0")
                parts = zgb.split("/")
                if len(parts) == 2:
                    total_up += int(parts[0]) if parts[0].isdigit() else 0
                    total_stocks += int(parts[1]) if parts[1].isdigit() else 0
        
        if total_stocks > 0:
            total_down = total_stocks - total_up
            return {
                "up": total_up,
                "down": total_down,
                "flat": 0,
                "total": total_stocks,
                "up_pct": round(total_up / total_stocks * 100, 2),
                "down_pct": round(total_down / total_stocks * 100, 2),
            }
        return {"up": 0, "down": 0, "flat": 0, "total": 0, "up_pct": 0, "down_pct": 0}
    except Exception as e:
        logger.error(f"获取市场宽度失败: {e}")
        raise


# ──────────────────────────────────────────────────────────
# 龙虎榜
# ──────────────────────────────────────────────────────────

def _get_dragon_tiger(trade_date: str = None, min_net_buy: float = None) -> dict:
    """每日全市场龙虎榜汇总（东财数据中心 RPT_DAILYBILLBOARD_DETAILSNEW）"""
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://data.eastmoney.com/",
    })

    def _try_fetch(target_date: str):
        data = _eastmoney_datacenter(
            "RPT_DAILYBILLBOARD_DETAILSNEW",
            filter_str=f"(TRADE_DATE>='{target_date}')(TRADE_DATE<='{target_date}')",
            page_size=500, sort_columns="BILLBOARD_NET_AMT", sort_types="-1",
            session=session,
        )
        return data

    # 尝试当天，若无数据则回退到最近5天（处理周末/节假日）
    data = _try_fetch(trade_date)
    if not data:
        for offset in range(1, 6):
            fallback_date = (datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=offset)).strftime("%Y-%m-%d")
            data = _try_fetch(fallback_date)
            if data:
                logger.info(f"龙虎榜 {trade_date} 无数据，回退到 {fallback_date}")
                break

    if not data:
        return {"date": trade_date, "total_records": 0, "stocks": []}

    stocks = []
    for row in data:
        net_buy = (row.get("BILLBOARD_NET_AMT") or 0) / 10000
        if min_net_buy is not None and net_buy < min_net_buy:
            continue
        stocks.append({
            "code": row.get("SECURITY_CODE", ""),
            "name": row.get("SECURITY_NAME_ABBR", ""),
            "reason": row.get("EXPLANATION", ""),
            "close": row.get("CLOSE_PRICE") or 0,
            "change_pct": round(float(row.get("CHANGE_RATE") or 0), 2),
            "net_buy_wan": round(net_buy, 1),
            "buy_wan": round((row.get("BILLBOARD_BUY_AMT") or 0) / 10000, 1),
            "sell_wan": round((row.get("BILLBOARD_SELL_AMT") or 0) / 10000, 1),
            "turnover_pct": round(float(row.get("TURNOVERRATE") or 0), 2),
            "amount_wan": round((row.get("ACCUM_AMOUNT") or 0) / 10000, 1),
        })
    return {
        "date": str(data[0].get("TRADE_DATE", ""))[:10],
        "total_records": len(stocks),
        "stocks": stocks,
    }


# ──────────────────────────────────────────────────────────
# 北向资金（同花顺 hsgtApi）
# ──────────────────────────────────────────────────────────

HSGT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/117.0.0.0 Safari/537.36",
    "Host": "data.hexin.cn",
    "Referer": "https://data.hexin.cn/",
}


def _get_northbound_flow() -> dict:
    """获取北向资金当日实时分钟流向（同花顺 hsgtApi）
    
    返回字段: time, hgt_yi(沪股通累计净买入亿元), sgt_yi(深股通累计净买入亿元)
    """
    url = "https://data.hexin.cn/market/hsgtApi/method/dayChart/"
    try:
        r = requests.get(url, headers=HSGT_HEADERS, timeout=10)
        r.raise_for_status()
        d = r.json()
        times = d.get("time", [])
        hgt = d.get("hgt", [])
        sgt = d.get("sgt", [])
        
        n = len(times)
        result = []
        for i in range(n):
            result.append({
                "time": times[i],
                "hgt_yi": hgt[i] if i < len(hgt) else None,
                "sgt_yi": sgt[i] if i < len(sgt) else None,
                "total_yi": (hgt[i] if i < len(hgt) and hgt[i] is not None else 0) + 
                            (sgt[i] if i < len(sgt) and sgt[i] is not None else 0),
            })
        
        logger.info(f"北向资金: {n}个时间点")
        return {"data": result, "total_points": n}
    except Exception as e:
        logger.error(f"获取北向资金失败: {e}")
        return {"data": [], "total_points": 0}


# ──────────────────────────────────────────────────────────
# 腾讯财经 Board API 辅助函数
# ──────────────────────────────────────────────────────────

TENCENT_BOARD_URL = "https://web.ifzq.gtimg.cn/appstock/app/board/index"

def _fetch_tencent_board() -> dict:
    """获取腾讯财经板块数据（行业排名 + 资金流向）
    
    push2.eastmoney.com 在当前网络环境下不可达，改用腾讯财经 Board API。
    返回 board/index 的完整 data 字段。
    """
    params = {"q": "sh000001"}
    resp = requests.get(TENCENT_BOARD_URL, params=params, headers=TENCENT_HEADERS, timeout=15)
    resp.raise_for_status()
    d = resp.json()
    if d.get("code") != 0:
        raise RuntimeError(f"腾讯板块API返回错误: code={d.get('code')}, msg={d.get('msg')}")
    return d.get("data", {})


# ──────────────────────────────────────────────────────────
# 行业板块排名（腾讯财经 Board API，push2 被屏蔽后的替代方案）
# ──────────────────────────────────────────────────────────

def _get_industry_ranking(top_n: int = 20) -> dict:
    """全行业涨跌幅排名（腾讯财经 Board API）
    
    数据字段：
    - bd_name: 板块名称
    - bd_code: 板块代码
    - bd_zdf: 涨跌幅(%)
    - bd_hsl: 换手率(%)
    - nzg_name/nzg_zdf: 领涨股名称/涨跌幅
    - 注：腾讯 Board API 仅返回 top 6 行业，无 up_count/down_count 字段
    """
    try:
        data = _fetch_tencent_board()
        rank = data.get("rank", {})
        plate_items = rank.get("plate", [])
        
        if not plate_items:
            logger.warning("腾讯行业排名返回空数据")
            return {"top": [], "bottom": [], "total": 0}

        # 构建排名列表（plate 按涨跌幅降序排列）
        all_rows = []
        for i, item in enumerate(plate_items):
            all_rows.append({
                "rank": i + 1,
                "code": item.get("bd_code", ""),
                "name": item.get("bd_name", ""),
                "change_pct": float(item.get("bd_zdf", 0) or 0),
                "change_amt": float(item.get("bd_zd", 0) or 0),
                "turnover": float(item.get("bd_hsl", 0) or 0),
                "leader": item.get("nzg_name", "") or "",
                "leader_code": item.get("nzg_code", "") or "",
                "leader_change": float(item.get("nzg_zdf", 0) or 0),
                "up_count": 0,   # 腾讯Board API无此字段
                "down_count": 0, # 腾讯Board API无此字段
                "amount_wan": 0,
                "net_inflow": 0,
            })
        
        # top: 涨幅前列（plate 已按 zdf 降序）
        top_rows = all_rows[:top_n]
        # bottom: 涨幅最小的（跌幅最大）
        # 当总数 <= top_n 时，取后半部分；否则取末尾 top_n 个
        if len(all_rows) <= top_n:
            mid = len(all_rows) // 2
            bottom_rows = list(reversed(all_rows[mid:]))
        else:
            bottom_rows = list(reversed(all_rows[-top_n:]))
        # 重新编号
        for i, row in enumerate(bottom_rows):
            row["rank"] = i + 1
        
        # 尝试从 fundflow 补充 up_count/down_count
        fundflow = data.get("fundflow", {})
        ff_plate = fundflow.get("plate", {})
        ff_items = ff_plate.get("top", []) + ff_plate.get("bottom", [])
        if ff_items:
            ff_map = {}
            for item in ff_items:
                ff_map[item.get("code", "")] = item
            
            for row in top_rows + bottom_rows:
                ff = ff_map.get(row["code"])
                if ff:
                    zgb = ff.get("zgb", "0/0")
                    parts = zgb.split("/")
                    if len(parts) == 2:
                        row["up_count"] = int(parts[0]) if parts[0].isdigit() else 0
                        total_stocks = int(parts[1]) if parts[1].isdigit() else 0
                        row["down_count"] = total_stocks - row["up_count"]
                    row["net_inflow"] = float(ff.get("zljlr", 0) or 0)
                    row["amount_wan"] = float(ff.get("cje", 0) or 0)
                    if not row["leader"]:
                        lzg = ff.get("lzg", {})
                        row["leader"] = lzg.get("name", "")
                        row["leader_change"] = float(lzg.get("zdf", 0) or 0)
        
        logger.info(f"行业排名: top={len(top_rows)}, bottom={len(bottom_rows)}")
        return {
            "top": top_rows,
            "bottom": bottom_rows,
            "total": len(all_rows),
        }
    except Exception as e:
        logger.error(f"获取行业排名失败: {e}")
        return {"top": [], "bottom": [], "total": 0}


# ──────────────────────────────────────────────────────────
# 涨停股（同花顺热点 + 腾讯财经行情补充，push2 被屏蔽后的替代方案）
# ──────────────────────────────────────────────────────────

# 涨停原因代码映射（保留，同花顺API已返回自然语言reason字段）
LIMIT_UP_REASON_MAP = {
    1: "其他",
    65: "概念题材",
    513: "业绩增长",
    577: "板块联动",
    1025: "热点题材",
    1089: "资金推动",
    1096: "消息刺激",
}

THS_HOT_URL = "http://zx.10jqka.com.cn/event/api/getharden"


def _get_limit_up(trade_date: str = None) -> dict:
    """获取当日涨停股票列表
    
    方案：同花顺热点API提供股票列表+题材归因reason，
         腾讯财经API补充实时行情（价格、涨跌幅等）。
    过滤条件：涨跌幅 >= 9.9%（涵盖主板10%、科创/创业板20%、北交所30%涨停）
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    try:
        # Step 1: 获取同花顺当日强势股列表
        url = f"{THS_HOT_URL}/date/{trade_date}/orderby/date/orderway/desc/charset/GBK/"
        r = requests.get(url, headers={"User-Agent": UA}, timeout=10)
        r.raise_for_status()
        d = r.json()
        
        if d.get("errocode", 0) != 0:
            logger.warning(f"同花顺热点API返回错误: {d.get('errormsg', '')}")
            return {"date": trade_date, "total": 0, "stocks": []}
        
        hot_rows = d.get("data") or []
        if not hot_rows:
            logger.warning(f"同花顺热点 {trade_date} 无数据（可能非交易日）")
            return {"date": trade_date, "total": 0, "stocks": []}

        # Step 2: 提取股票代码，通过腾讯财经获取实时行情
        codes = [row.get("code", "") for row in hot_rows if row.get("code")]
        if not codes:
            return {"date": trade_date, "total": 0, "stocks": []}
        
        quotes = {}
        try:
            quotes = tencent_quote(codes)
        except Exception as e:
            logger.warning(f"涨停股行情补充失败: {e}")
        
        # Step 3: 合并数据，过滤涨停股
        stocks = []
        for row in hot_rows:
            code = row.get("code", "")
            q = quotes.get(code, {})
            change_pct = q.get("change_pct", 0)
            
            # 涨停阈值 >= 9.9%
            if change_pct < 9.9:
                continue
            
            reason_text = row.get("reason", "") or ""
            stocks.append({
                "code": code,
                "name": row.get("name", q.get("name", "")),
                "close": q.get("price", 0),
                "change_pct": round(change_pct, 2),
                "change_amt": round(q.get("change_amt", 0), 2),
                "limit_up_price": round(q.get("limit_up", 0), 2),
                "turnover_pct": round(q.get("turnover_pct", 0), 2),
                "amount_wan": round(q.get("amount_wan", 0), 2),
                "reason": reason_text,
            })
        
        logger.info(f"涨停股: 同花顺{len(hot_rows)}只 → 行情补充后涨停{len(stocks)}只")
        return {"date": trade_date, "total": len(stocks), "stocks": stocks}
        
    except Exception as e:
        logger.error(f"获取涨停股失败: {e}")
        return {"date": trade_date, "total": 0, "stocks": []}


# ──────────────────────────────────────────────────────────
# 资金流向（腾讯财经 Board API，push2his 被屏蔽后的替代方案）
# ──────────────────────────────────────────────────────────

def _get_fund_flow(code: str = None, days: int = 5) -> dict:
    """获取资金流向数据

    Args:
        code: 个股代码，None 则返回全市场资金流向
        days: 数据天数
    """
    try:
        if code:
            return _get_stock_fund_flow(code, days)
        return _get_market_fund_flow(days)
    except Exception as e:
        logger.error(f"获取资金流向失败: {e}")
        return {
            "type": "market",
            "total_inflow": 0, "total_outflow": 0, "net_flow": 0,
            "sector_flows": [],
        }


def _get_market_fund_flow(days: int = 5) -> dict:
    """全市场资金流向 + 行业资金流向（腾讯财经 Board API）
    
    腾讯 Board API fundflow.plate 提供：
    - top: 当日主力净流入前3行业
    - bottom: 当日主力净流出前3行业
    - 每个行业包含：name, zdf(涨跌幅), zljlr(主力净流入万元), zgb(涨家/总家), lzg(领涨股)
    """
    try:
        data = _fetch_tencent_board()
        fundflow = data.get("fundflow", {})
        ff_plate = fundflow.get("plate", {})
        
        sector_flows = []
        total_in = 0.0
        total_out = 0.0
        
        # 合并流入和流出行业
        for section_key in ["top", "bottom"]:
            items = ff_plate.get(section_key, [])
            for item in items:
                zljlr = float(item.get("zljlr", 0) or 0)  # 万元
                name = item.get("name", "")
                zdf = float(item.get("zdf", 0) or 0)
                zgb = item.get("zgb", "0/0")
                
                # 解析涨跌家数
                parts = zgb.split("/")
                up_count = int(parts[0]) if len(parts) > 0 and parts[0].isdigit() else 0
                total_stocks = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
                down_count = total_stocks - up_count
                
                if zljlr > 0:
                    total_in += zljlr
                else:
                    total_out += abs(zljlr)
                
                sector_flows.append({
                    "name": name,
                    "change_pct": round(zdf, 2),
                    "net_flow": round(zljlr, 2),  # 万元
                    "up_count": up_count,
                    "down_count": down_count,
                })
        
        # 按净流入降序排列
        sector_flows.sort(key=lambda x: x["net_flow"], reverse=True)
        net = total_in - total_out
        
        logger.info(f"资金流向: 行业{len(sector_flows)}个, 净流入{net:.0f}万元")
        return {
            "type": "market",
            "total_inflow": round(total_in, 2),
            "total_outflow": round(total_out, 2),
            "net_flow": round(net, 2),
            "sector_flows": sector_flows,
        }
    except Exception as e:
        logger.error(f"获取市场资金流向失败: {e}")
        return {"type": "market", "total_inflow": 0, "total_outflow": 0, "net_flow": 0, "sector_flows": []}


def _get_stock_fund_flow(code: str, days: int = 5) -> dict:
    """个股资金流向（push2his 在当前网络环境下不可达，返回空数据）"""
    logger.warning(f"个股资金流向 {code}: push2his 不可达，返回空数据")
    return {"type": "stock", "code": code, "data": [], "net_flow": 0}


# ──────────────────────────────────────────────────────────
# 东财数据中心通用查询
# ──────────────────────────────────────────────────────────

def _eastmoney_datacenter(report_name: str, columns: str = "ALL",
                           filter_str: str = "", page_size: int = 50,
                           sort_columns: str = "", sort_types: str = "-1",
                           session: requests.Session = None) -> list[dict]:
    """东财数据中心统一查询"""
    params = {
        "reportName": report_name, "columns": columns,
        "filter": filter_str, "pageNumber": "1", "pageSize": str(page_size),
        "sortColumns": sort_columns, "sortTypes": sort_types,
        "source": "WEB", "client": "WEB",
    }
    headers = {"User-Agent": UA, "Referer": "https://data.eastmoney.com/"}
    if session:
        r = session.get(DATACENTER_URL, params=params, headers=headers, timeout=15)
    else:
        r = requests.get(DATACENTER_URL, params=params, headers=headers, timeout=15)
    r.raise_for_status()
    d = r.json()
    if d.get("result") and d["result"].get("data"):
        return d["result"]["data"]
    return []


@router.get("/index")
async def get_market_index(
    date: Optional[str] = Query(default=None, description="历史日期 YYYY-MM-DD，不传则返回当日数据"),
):
    """获取主要指数行情（上证指数、沪深300、创业板指等）"""
    # 判断是否为历史数据查询
    is_historical = date is not None
    cache_key = f"market_index_{date}" if is_historical else "market_index"
    
    # 先查缓存
    cached_data = quote_cache.get(cache_key)
    if cached_data is not None:
        return {"code": 0, "msg": "success", "data": cached_data, "cached": True}
    try:
        if is_historical:
            result = await run_in_threadpool(_get_index_historical_quotes, date)
        else:
            result = await run_in_threadpool(_get_index_quotes)
        # 写入缓存（TTL 5分钟，历史数据变更频率低）
        quote_cache.put(cache_key, result, ttl=300)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"获取指数行情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取指数行情失败: {str(e)}")


@router.get("/turnover")
async def get_market_turnover_api():
    """获取市场成交额统计"""
    cached = market_cache.get("market_turnover")
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_market_turnover)
        market_cache.put("market_turnover", result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"获取成交额统计失败: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"sh_amount_yi": 0, "sz_amount_yi": 0, "total_amount_yi": 0}}


@router.get("/breadth")
async def get_market_breadth_api(
    date: Optional[str] = Query(default=None, description="历史日期 YYYY-MM-DD，不传则返回当日数据"),
):
    """获取市场涨跌家数统计（失败时返回空数据，不报500）"""
    # 历史日期不支持市场统计（东财API仅提供实时数据）
    if date is not None:
        return {"code": 0, "msg": "历史市场统计暂不支持", "data": {"up": 0, "down": 0, "flat": 0, "total": 0, "up_pct": 0, "down_pct": 0}, "historical": True}
    
    cached_data = market_cache.get("market_breadth")
    if cached_data is not None:
        return {"code": 0, "msg": "success", "data": cached_data, "cached": True}
    try:
        result = await run_in_threadpool(_get_market_breadth)
        market_cache.put("market_breadth", result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"获取市场涨跌统计失败: {e}")
        # 优雅降级：返回空数据而非500
        return {"code": 0, "msg": "数据暂不可用", "data": {"up": 0, "down": 0, "flat": 0, "total": 0, "up_pct": 0, "down_pct": 0}}


@router.get("/cache/clear")
async def clear_market_cache(user: dict = Depends(require_auth)):
    """清除市场数据缓存（需要认证）"""
    market_cache.clear()
    quote_cache.clear()
    data_cache.clear()
    return {"code": 0, "msg": "缓存已清除"}


# ──────────────────────────────────────────────────────────
# 龙虎榜 / 行业 / 涨停 / 资金流 路由
# ──────────────────────────────────────────────────────────


@router.get("/dragon-tiger")
async def get_dragon_tiger_api(
    trade_date: Optional[str] = Query(default=None, description="交易日期 YYYY-MM-DD"),
    min_net_buy: Optional[float] = Query(default=None, description="最小净买额(万元)"),
):
    """获取龙虎榜数据"""
    cached_key = f"dragon_tiger_{trade_date}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_dragon_tiger, trade_date, min_net_buy)
        market_cache.put(cached_key, result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"龙虎榜接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"date": trade_date or "", "total_records": 0, "stocks": []}}


@router.get("/hot-stocks")
async def get_hot_stocks_api(
    date: Optional[str] = Query(default=None, description="日期 YYYY-MM-DD"),
):
    """获取热点题材强势股（同花顺热点归因接口）"""
    cached_key = f"hot_stocks_{date}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        url = (
            f"http://zx.10jqka.com.cn/event/api/getharden/"
            f"date/{date}/orderby/date/orderway/desc/charset/GBK/"
        )
        headers = {"User-Agent": UA}
        resp = await run_in_threadpool(
            lambda: requests.get(url, headers=headers, timeout=10)
        )
        resp.raise_for_status()
        d = resp.json()
        if d.get("errocode", 0) != 0:
            logger.warning(f"同花顺热点接口返回错误: {d.get('errormsg', '')}")
            return {"code": 0, "msg": "数据暂不可用", "data": []}

        rows = d.get("data") or []
        result = []
        for row in rows:
            result.append({
                "code": row.get("code", ""),
                "name": row.get("name", ""),
                "reason": row.get("reason", ""),
                "close": float(row.get("close") or 0),
                "change_amt": float(row.get("zhangdie") or 0),
                "change_pct": float(row.get("zhangfu") or 0),
                "turnover_pct": float(row.get("huanshou") or 0),
                "amount": float(row.get("chengjiaoe") or 0),
                "vol": float(row.get("chengjiaoliang") or 0),
                "dde_net": float(row.get("ddejingliang") or 0),
                "market": row.get("market", ""),
            })

        # 同花顺API不返回实时行情，用腾讯行情补充涨幅/成交额/换手率
        codes = [r["code"] for r in result if r["code"]]
        if codes:
            try:
                quotes = tencent_quote(codes)
                for item in result:
                    q = quotes.get(item["code"])
                    if q:
                        item["change_pct"] = q.get("change_pct", item["change_pct"])
                        item["change_amt"] = q.get("change_amt", item["change_amt"])
                        item["amount"] = q.get("amount_wan", 0) * 10000  # 万→元
                        item["turnover_pct"] = q.get("turnover_pct", item["turnover_pct"])
                        item["close"] = q.get("price", item["close"])
            except Exception as e:
                logger.warning(f"热点题材行情补充失败: {e}")

        market_cache.put(cached_key, result, ttl=300)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"热点题材接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


@router.get("/industry")
async def get_industry_api(
    top_n: int = Query(default=20, description="返回行业数量"),
):
    """获取行业板块排名"""
    cached_key = "industry_ranking"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_industry_ranking, top_n)
        market_cache.put(cached_key, result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"行业排名接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"top": [], "bottom": [], "total": 0}}


@router.get("/limit-up")
async def get_limit_up_api(
    trade_date: Optional[str] = Query(default=None, description="交易日期 YYYY-MM-DD"),
):
    """获取涨停股票列表"""
    cached_key = f"limit_up_{trade_date}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_limit_up, trade_date)
        market_cache.put(cached_key, result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"涨停股接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"date": trade_date or "", "total": 0, "stocks": []}}


@router.get("/fund-flow")
async def get_fund_flow_api(
    code: Optional[str] = Query(default=None, description="股票代码，不传则返回全市场资金流向"),
    days: int = Query(default=5, description="数据天数"),
):
    """获取资金流向数据"""
    cached_key = f"fund_flow_{code}_{days}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_fund_flow, code, days)
        market_cache.put(cached_key, result, ttl=120)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"资金流向接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {
            "type": "market", "total_inflow": 0, "total_outflow": 0,
            "net_flow": 0, "sector_flows": [],
        }}


@router.get("/northbound")
async def get_northbound_api():
    """获取北向资金当日实时分钟流向"""
    cached = market_cache.get("northbound_flow")
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_northbound_flow)
        market_cache.put("northbound_flow", result, ttl=60)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"北向资金接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"data": [], "total_points": 0}}


@router.get("/sentiment")
async def get_market_sentiment():
    """获取市场情绪概览（整合涨跌家数、成交额、北向资金）"""
    cached = market_cache.get("market_sentiment")
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    
    try:
        # 并行获取三个数据源
        breadth_task = run_in_threadpool(_get_market_breadth)
        turnover_task = run_in_threadpool(_get_market_turnover)
        northbound_task = run_in_threadpool(_get_northbound_flow)
        
        breadth, turnover, northbound = await asyncio.gather(
            breadth_task, turnover_task, northbound_task, return_exceptions=True
        )
        
        # 处理异常结果
        if isinstance(breadth, Exception):
            logger.error(f"获取涨跌家数失败: {breadth}")
            breadth = {"up": 0, "down": 0, "flat": 0, "total": 0, "up_pct": 0, "down_pct": 0}
        
        if isinstance(turnover, Exception):
            logger.error(f"获取成交额失败: {turnover}")
            turnover = {"sh_amount_yi": 0, "sz_amount_yi": 0, "total_amount_yi": 0}
        
        if isinstance(northbound, Exception):
            logger.error(f"获取北向资金失败: {northbound}")
            northbound = {"data": [], "total_points": 0}
        
        # 提取北向资金最新值
        latest_northbound = 0
        if northbound.get("data"):
            latest_northbound = northbound["data"][-1].get("total_yi", 0)
        
        result = {
            "breadth": breadth,
            "turnover": turnover,
            "northbound": {
                "latest_yi": latest_northbound,
                "total_points": northbound.get("total_points", 0)
            }
        }
        
        market_cache.put("market_sentiment", result, ttl=60)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    
    except Exception as e:
        logger.error(f"市场情绪概览接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {
            "breadth": {"up": 0, "down": 0, "flat": 0, "total": 0, "up_pct": 0, "down_pct": 0},
            "turnover": {"sh_amount_yi": 0, "sz_amount_yi": 0, "total_amount_yi": 0},
            "northbound": {"latest_yi": 0, "total_points": 0}
        }}


# ──────────────────────────────────────────────────────────
# 融资融券（东财 datacenter-web）
# ──────────────────────────────────────────────────────────

def _get_margin_trading(trade_date: str = None, top_n: int = 50) -> dict:
    """获取融资融券数据（东财 RPTA_WEB_RZRQ_GGMX）

    返回当日融资余额/买入额/偿还额最大的个股
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://data.eastmoney.com/",
    })

    def _try_fetch(target_date: str):
        return _eastmoney_datacenter(
            "RPTA_WEB_RZRQ_GGMX",
            filter_str=f"(DATE>='{target_date}')(DATE<='{target_date}')",
            page_size=top_n, sort_columns="RZYE", sort_types="-1",
            session=session,
        )

    data = _try_fetch(trade_date)
    if not data:
        for offset in range(1, 6):
            fallback = (datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=offset)).strftime("%Y-%m-%d")
            data = _try_fetch(fallback)
            if data:
                trade_date = fallback
                break

    if not data:
        return {"date": trade_date, "total": 0, "stocks": []}

    stocks = []
    for row in data:
        # 金额单位是元，转换为万元
        rz_ye = float(row.get("RZYE") or 0) / 10000  # 融资余额
        rz_mre = float(row.get("RZMRE") or 0) / 10000  # 融资买入额
        rz_che = float(row.get("RZCHE") or 0) / 10000  # 融资偿还额
        rq_ye = float(row.get("RQYE") or 0) / 10000  # 融券余额
        rzrq_ye = float(row.get("RZRQYE") or 0) / 10000  # 融资融券余额

        # SPJ字段单位不一致：有些是元，有些是分
        # 如果SPJ > 1000，说明单位是分，需要除以100
        spj = float(row.get("SPJ") or 0)
        close_price = spj / 100 if spj > 1000 else spj

        stocks.append({
            "code": row.get("SCODE", ""),
            "name": row.get("SECNAME", ""),
            "close": round(close_price, 2),
            "change_pct": round(float(row.get("ZDF") or 0), 2),
            "rz_ye": round(rz_ye, 2),
            "rz_buy": round(rz_mre, 2),
            "rz_repay": round(rz_che, 2),
            "rq_ye": round(rq_ye, 2),
            "rzrq_ye": round(rzrq_ye, 2),
        })

    return {"date": trade_date, "total": len(stocks), "stocks": stocks}


# ──────────────────────────────────────────────────────────
# 大宗交易（东财 datacenter-web）
# ─────────────────────────────────────────────────────────

def _get_block_trade(trade_date: str = None, top_n: int = 50) -> dict:
    """获取大宗交易数据（东财 RPT_DATA_BLOCKTRADE）

    注意：该接口需要按个股查询，这里查询融资余额前50的股票
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://data.eastmoney.com/",
    })

    # 先获取融资余额前50的股票代码
    margin_data = _eastmoney_datacenter(
        "RPTA_WEB_RZRQ_GGMX",
        filter_str=f"(DATE>='{trade_date}')(DATE<='{trade_date}')",
        page_size=top_n, sort_columns="RZYE", sort_types="-1",
        session=session,
    )

    if not margin_data:
        for offset in range(1, 6):
            fallback = (datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=offset)).strftime("%Y-%m-%d")
            margin_data = _eastmoney_datacenter(
                "RPTA_WEB_RZRQ_GGMX",
                filter_str=f"(DATE>='{fallback}')(DATE<='{fallback}')",
                page_size=top_n, sort_columns="RZYE", sort_types="-1",
                session=session,
            )
            if margin_data:
                trade_date = fallback
                break

    if not margin_data:
        return {"date": trade_date, "total": 0, "stocks": []}

    # 获取这些股票的大宗交易数据
    stocks = []
    for row in margin_data:
        code = row.get("SCODE", "")
        if not code:
            continue

        # 查询该股票的大宗交易
        block_data = _eastmoney_datacenter(
            "RPT_DATA_BLOCKTRADE",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=10, sort_columns="TRADE_DATE", sort_types="-1",
            session=session,
        )

        for block_row in block_data:
            # 过滤日期
            trade_dt = str(block_row.get("TRADE_DATE", ""))[:10]
            if trade_dt != trade_date:
                continue
            close = float(block_row.get("CLOSE_PRICE") or 0)
            deal_price = float(block_row.get("DEAL_PRICE") or 0)
            premium = ((deal_price / close - 1) * 100) if close else 0

            stocks.append({
                "code": code,
                "name": row.get("SECNAME", ""),
                "close": close,
                "change_pct": round(float(row.get("ZDF") or 0), 2),
                "deal_price": deal_price,
                "deal_volume": int(block_row.get("DEAL_VOLUME") or 0),
                "deal_amount": round(float(block_row.get("DEAL_AMT") or 0) / 10000, 2),  # 元→万元
                "premium_rate": round(premium, 2),
                "buyer": block_row.get("BUYER_NAME", ""),
                "seller": block_row.get("SELLER_NAME", ""),
            })

    return {"date": trade_date, "total": len(stocks), "stocks": stocks}


# ──────────────────────────────────────────────────────────
# 股东户数（东财 datacenter-web）
# ──────────────────────────────────────────────────────────

def _get_shareholder_count(trade_date: str = None, top_n: int = 50) -> dict:
    """获取股东户数变化数据（东财 RPT_HOLDERNUMLATEST）

    注意：该接口需要按个股查询，这里查询融资余额前50的股票
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://data.eastmoney.com/",
    })

    # 先获取融资余额前50的股票代码
    margin_data = _eastmoney_datacenter(
        "RPTA_WEB_RZRQ_GGMX",
        filter_str=f"(DATE>='{trade_date}')(DATE<='{trade_date}')",
        page_size=top_n, sort_columns="RZYE", sort_types="-1",
        session=session,
    )

    if not margin_data:
        for offset in range(1, 6):
            fallback = (datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=offset)).strftime("%Y-%m-%d")
            margin_data = _eastmoney_datacenter(
                "RPTA_WEB_RZRQ_GGMX",
                filter_str=f"(DATE>='{fallback}')(DATE<='{fallback}')",
                page_size=top_n, sort_columns="RZYE", sort_types="-1",
                session=session,
            )
            if margin_data:
                trade_date = fallback
                break

    if not margin_data:
        return {"date": trade_date, "total": 0, "stocks": []}

    # 获取这些股票的股东户数数据
    stocks = []
    for row in margin_data:
        code = row.get("SCODE", "")
        if not code:
            continue

        # 查询该股票的股东户数
        holder_data = _eastmoney_datacenter(
            "RPT_HOLDERNUMLATEST",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=1, sort_columns="END_DATE", sort_types="-1",
            session=session,
        )

        for holder_row in holder_data:
            # 人均持股（万股/户）= A股总股本(股) / 股东户数(户) / 10000
            # 优先使用 TOTAL_A_SHARES，备选 TOTAL_SHARES
            total_shares_raw = holder_row.get("TOTAL_A_SHARES") or holder_row.get("TOTAL_SHARES")
            total_shares = float(total_shares_raw) if total_shares_raw else 0

            holder_num = int(holder_row.get("HOLDER_NUM") or 0)
            # 人均持股（万股/户）= 总股本(股) / 股东户数(户) / 10000
            avg_holding = round(total_shares / holder_num / 10000, 2) if holder_num > 0 else 0

            stocks.append({
                "code": code,
                "name": row.get("SECNAME", ""),
                "end_date": str(holder_row.get("END_DATE", ""))[:10],
                "holder_num": holder_num,
                "holder_change": int(holder_row.get("HOLDER_NUM_CHANGE") or 0),
                "holder_change_rate": round(float(holder_row.get("HOLDER_NUM_RATIO") or 0), 2),
                "avg_holding": avg_holding,
                "price": float(row.get("SPJ") or 0) / 100,
                "change_pct": round(float(row.get("ZDF") or 0), 2),
            })

    return {"date": trade_date, "total": len(stocks), "stocks": stocks}


# ──────────────────────────────────────────────────────────
# 融资融券 / 大宗交易 / 股东户数 路由
# ──────────────────────────────────────────────────────────


@router.get("/margin-trading")
async def get_margin_trading_api(
    trade_date: Optional[str] = Query(default=None, description="交易日期 YYYY-MM-DD"),
    top_n: int = Query(default=50, description="返回股票数量"),
):
    """获取融资融券数据"""
    cached_key = f"margin_trading_{trade_date}_{top_n}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_margin_trading, trade_date, top_n)
        market_cache.put(cached_key, result, ttl=300)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"融资融券接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"date": trade_date or "", "total": 0, "stocks": []}}


@router.get("/block-trade")
async def get_block_trade_api(
    trade_date: Optional[str] = Query(default=None, description="交易日期 YYYY-MM-DD"),
    top_n: int = Query(default=50, description="返回股票数量"),
):
    """获取大宗交易数据"""
    cached_key = f"block_trade_{trade_date}_{top_n}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_block_trade, trade_date, top_n)
        market_cache.put(cached_key, result, ttl=300)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"大宗交易接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"date": trade_date or "", "total": 0, "stocks": []}}


@router.get("/shareholder-count")
async def get_shareholder_count_api(
    trade_date: Optional[str] = Query(default=None, description="交易日期 YYYY-MM-DD"),
    top_n: int = Query(default=50, description="返回股票数量"),
):
    """获取股东户数变化数据"""
    cached_key = f"shareholder_count_{trade_date}_{top_n}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_shareholder_count, trade_date, top_n)
        market_cache.put(cached_key, result, ttl=600)  # 股东户数按季度更新，缓存10分钟
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"股东户数接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"date": trade_date or "", "total": 0, "stocks": []}}


# ──────────────────────────────────────────────────────────
# 个股资金流（分钟级 + 120日日级）
# ──────────────────────────────────────────────────────────

def _get_stock_fund_flow_minute(code: str) -> list[dict]:
    """个股资金流（分钟级，当日盘中）- 东财 push2"""
    secid = f"1.{code}" if code.startswith("6") else f"0.{code}"
    url = "https://push2.eastmoney.com/api/qt/stock/fflow/kline/get"
    params = {
        "secid": secid, "klt": 1,
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57",
    }
    headers = {
        "User-Agent": UA,
        "Referer": "https://quote.eastmoney.com/",
        "Origin": "https://quote.eastmoney.com",
    }
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        d = r.json()
    except Exception as e:
        logger.warning(f"push2 资金流请求失败: {e}")
        return []

    rows = []
    for line in d.get("data", {}).get("klines", []):
        parts = line.split(",")
        if len(parts) >= 6:
            rows.append({
                "time": parts[0],
                "main_net": float(parts[1]),
                "small_net": float(parts[2]),
                "mid_net": float(parts[3]),
                "large_net": float(parts[4]),
                "super_net": float(parts[5]),
            })
    return rows


def _get_stock_fund_flow_120d(code: str) -> list[dict]:
    """个股资金流（日级，最近120个交易日）- 东财 push2his"""
    market_code = 1 if code.startswith("6") else 0
    url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
    params = {
        "secid": f"{market_code}.{code}",
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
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


@router.get("/fund-flow/minute/{code}")
async def get_stock_fund_flow_minute_api(code: str):
    """获取个股资金流（分钟级）"""
    cached_key = f"fund_flow_minute_{code}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_stock_fund_flow_minute, code)
        market_cache.put(cached_key, result, ttl=60)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"个股分钟资金流接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


@router.get("/fund-flow/120d/{code}")
async def get_stock_fund_flow_120d_api(code: str):
    """获取个股资金流（120日日级）"""
    cached_key = f"fund_flow_120d_{code}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_stock_fund_flow_120d, code)
        data_cache.put(cached_key, result, ttl=3600)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"个股120日资金流接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


# ──────────────────────────────────────────────────────────
# 研报列表 + PDF下载（东财 reportapi）
# ──────────────────────────────────────────────────────────

REPORT_API_URL = "https://reportapi.eastmoney.com/report/list"
PDF_TPL = "https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"


def _get_stock_reports(code: str, max_pages: int = 3) -> list[dict]:
    """获取个股研报列表"""
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})
    all_records = []
    for page in range(1, max_pages + 1):
        params = {
            "industryCode": "*", "pageSize": "50", "industry": "*",
            "rating": "*", "ratingChange": "*",
            "beginTime": "2020-01-01", "endTime": "2030-01-01",
            "pageNo": str(page), "fields": "", "qType": "0",
            "orgCode": "", "code": code, "rcode": "",
            "p": str(page), "pageNum": str(page), "pageNumber": str(page),
        }
        try:
            r = session.get(REPORT_API_URL, params=params, timeout=30)
            d = r.json()
            rows = d.get("data") or []
            if not rows:
                break
            for row in rows:
                all_records.append({
                    "title": row.get("title", ""),
                    "publish_date": (row.get("publishDate") or "")[:10],
                    "org_name": row.get("orgSName", ""),
                    "info_code": row.get("infoCode", ""),
                    "rating": row.get("emRatingName", ""),
                    "industry": row.get("indvInduName", ""),
                    "eps_this_year": row.get("predictThisYearEps"),
                    "eps_next_year": row.get("predictNextYearEps"),
                    "eps_next_two_year": row.get("predictNextTwoYearEps"),
                    "pdf_url": PDF_TPL.format(info_code=row.get("infoCode", "")),
                })
            if page >= (d.get("TotalPage", 1) or 1):
                break
            time.sleep(0.3)
        except Exception as e:
            logger.warning(f"研报获取失败 page={page}: {e}")
            break
    return all_records


@router.get("/reports/{code}")
async def get_stock_reports_api(code: str, max_pages: int = Query(default=3, description="最大页数")):
    """获取个股研报列表"""
    cached_key = f"reports_{code}_{max_pages}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_stock_reports, code, max_pages)
        data_cache.put(cached_key, result, ttl=300)  # 研报5分钟缓存，支持切换股票
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"研报接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


# ──────────────────────────────────────────────────────────
# 新闻层（东财个股新闻 + 财联社快讯 + 东财7x24）
# ──────────────────────────────────────────────────────────

def _get_stock_news_eastmoney(code: str, page_size: int = 20) -> list[dict]:
    """东财个股公告（使用 np-anotice-stock API）"""
    url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
    params = {
        "sr": "-1",
        "page_size": str(page_size),
        "page_index": "1",
        "ann_type": "SHA,SZA,BJA",
        "client_source": "web",
        "stock_list": code,
        "f_node": "0",
        "s_node": "0",
    }
    headers = {"User-Agent": UA, "Referer": "https://data.eastmoney.com/"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        d = r.json()
        rows = []
        for item in d.get("data", {}).get("list", []):
            rows.append({
                "title": item.get("title", item.get("title_ch", "")),
                "content": item.get("title", item.get("title_ch", "")),
                "time": item.get("display_time", item.get("notice_date", "")),
                "source": "东财公告",
                "url": f"https://data.eastmoney.com/notices/detail/{code}/{item.get('art_code', '')}.html",
            })
        return rows
    except Exception as e:
        logger.warning(f"东财个股公告获取失败: {e}")
        return []


def _get_cls_telegraph(page_size: int = 50) -> list[dict]:
    """财联社电报（全市场实时快讯）- 使用新接口"""
    # 尝试多个可能的财联社接口
    urls = [
        {
            "url": "https://www.cls.cn/nodeapi/telegraphList",
            "params": {"rn": str(page_size), "page": "1"},
            "parse": lambda d: d.get("data", {}).get("roll_data", []),
        },
        {
            "url": "https://www.cls.cn/v1/roll/get_roll_list",
            "params": {"rn": str(page_size), "page": "1"},
            "parse": lambda d: d.get("data", {}).get("roll_data", []),
        },
    ]
    headers = {
        "User-Agent": UA,
        "Referer": "https://www.cls.cn/",
        "Accept": "application/json",
    }
    for api in urls:
        try:
            r = requests.get(api["url"], params=api["params"], headers=headers, timeout=10)
            if r.status_code != 200:
                continue
            d = r.json()
            items = api["parse"](d)
            if items:
                return [{
                    "title": item.get("title", "") or item.get("brief", ""),
                    "content": item.get("content", "") or item.get("brief", ""),
                    "time": item.get("ctime", item.get("display_time", "")),
                } for item in items]
        except Exception:
            continue

    # 备用：使用东财全球资讯
    logger.warning("财联社接口均不可用，使用东财全球资讯作为备用")
    return _get_eastmoney_global_news(page_size)


def _get_eastmoney_global_news(page_size: int = 50) -> list[dict]:
    """东财全球资讯（7x24 滚动）"""
    url = "https://np-weblist.eastmoney.com/comm/web/getFastNewsList"
    params = {
        "client": "web", "biz": "web_724", "fastColumn": "102", "sortEnd": "",
        "pageSize": str(page_size), "req_trace": str(uuid.uuid4()),
    }
    headers = {"User-Agent": UA, "Referer": "https://kuaixun.eastmoney.com/"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        d = r.json()
        return [{
            "title": item.get("title", ""),
            "summary": item.get("summary", "")[:200],
            "time": item.get("showTime", ""),
        } for item in d.get("data", {}).get("fastNewsList", [])]
    except Exception as e:
        logger.warning(f"东财全球资讯获取失败: {e}")
        return []


@router.get("/news/stock/{code}")
async def get_stock_news_api(code: str, page_size: int = Query(default=20)):
    """获取个股新闻（东财）"""
    cached_key = f"news_stock_{code}_{page_size}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_stock_news_eastmoney, code, page_size)
        market_cache.put(cached_key, result, ttl=300)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"个股新闻接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


@router.get("/news/cls")
async def get_cls_telegraph_api(page_size: int = Query(default=50)):
    """获取财联社快讯"""
    cached_key = f"news_cls_{page_size}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_cls_telegraph, page_size)
        market_cache.put(cached_key, result, ttl=60)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"财联社快讯接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


@router.get("/news/global")
async def get_global_news_api(page_size: int = Query(default=50)):
    """获取东财全球资讯（7x24）"""
    cached_key = f"news_global_{page_size}"
    cached = market_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_eastmoney_global_news, page_size)
        market_cache.put(cached_key, result, ttl=60)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"全球资讯接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


# ──────────────────────────────────────────────────────────
# 限售解禁日历（东财 datacenter-web）
# ──────────────────────────────────────────────────────────

def _get_lockup_expiry(code: str, trade_date: str = None, forward_days: int = 90) -> dict:
    """限售解禁日历"""
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})

    # 历史解禁
    history_data = _eastmoney_datacenter(
        "RPT_LIFT_STAGE",
        filter_str=f'(SECURITY_CODE="{code}")',
        page_size=15, sort_columns="FREE_DATE", sort_types="-1",
        session=session,
    )
    history = [{
        "date": str(row.get("FREE_DATE", ""))[:10],
        "type": row.get("LIMITED_STOCK_TYPE", ""),
        "shares": row.get("FREE_SHARES_NUM", 0),
        "ratio": row.get("FREE_RATIO", 0),
    } for row in history_data]

    # 未来解禁
    end_date = (datetime.strptime(trade_date, "%Y-%m-%d") + timedelta(days=forward_days)).strftime("%Y-%m-%d")
    upcoming_data = _eastmoney_datacenter(
        "RPT_LIFT_STAGE",
        filter_str=f'(SECURITY_CODE="{code}")(FREE_DATE>=\'{trade_date}\')(FREE_DATE<=\'{end_date}\')',
        page_size=20, sort_columns="FREE_DATE", sort_types="1",
        session=session,
    )
    upcoming = [{
        "date": str(row.get("FREE_DATE", ""))[:10],
        "type": row.get("LIMITED_STOCK_TYPE", ""),
        "shares": row.get("FREE_SHARES_NUM", 0),
        "ratio": row.get("FREE_RATIO", 0),
    } for row in upcoming_data]

    return {"code": code, "history": history, "upcoming": upcoming}


@router.get("/lockup-expiry/{code}")
async def get_lockup_expiry_api(
    code: str,
    trade_date: Optional[str] = Query(default=None),
    forward_days: int = Query(default=90),
):
    """获取限售解禁日历"""
    cached_key = f"lockup_{code}_{trade_date}_{forward_days}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_lockup_expiry, code, trade_date, forward_days)
        data_cache.put(cached_key, result, ttl=3600)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"限售解禁接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"code": code, "history": [], "upcoming": []}}


# ──────────────────────────────────────────────────────────
# 分红送转历史（东财 datacenter-web）
# ──────────────────────────────────────────────────────────

def _get_dividend_history(code: str, page_size: int = 20) -> list[dict]:
    """分红送转历史"""
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})
    data = _eastmoney_datacenter(
        "RPT_SHAREBONUS_DET",
        filter_str=f'(SECURITY_CODE="{code}")',
        page_size=page_size, sort_columns="EX_DIVIDEND_DATE", sort_types="-1",
        session=session,
    )
    return [{
        "date": str(row.get("EX_DIVIDEND_DATE", ""))[:10],
        "bonus_rmb": row.get("PRETAX_BONUS_RMB", 0),
        "transfer_ratio": row.get("TRANSFER_RATIO", 0),
        "bonus_ratio": row.get("BONUS_RATIO", 0),
        "plan": row.get("ASSIGN_PROGRESS", ""),
    } for row in data]


@router.get("/dividend/{code}")
async def get_dividend_api(code: str, page_size: int = Query(default=20)):
    """获取分红送转历史"""
    cached_key = f"dividend_{code}_{page_size}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_dividend_history, code, page_size)
        data_cache.put(cached_key, result, ttl=3600)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"分红送转接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}


# ──────────────────────────────────────────────────────────
# AKShare 基本面财务层（V3.2 新增）
# ──────────────────────────────────────────────────────────

def _get_financial_metrics(code: str) -> dict:
    """从东财数据中心获取核心财务指标（三大报表 + 财务摘要）"""
    result = {}
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://data.eastmoney.com/"})

    # 1. 资产负债表
    try:
        data = _eastmoney_datacenter(
            "RPT_DMSK_FN_BALANCE",
            columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,TOTAL_ASSETS,TOTAL_LIABILITIES,TOTAL_EQUITY",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=1, sort_columns="REPORT_DATE", sort_types="-1",
            session=session,
        )
        if data:
            row = data[0]
            result["total_assets_yi"] = round(float(row.get("TOTAL_ASSETS", 0) or 0) / 1e8, 2)
            result["total_liabilities_yi"] = round(float(row.get("TOTAL_LIABILITIES", 0) or 0) / 1e8, 2)
            result["total_equity_yi"] = round(float(row.get("TOTAL_EQUITY", 0) or 0) / 1e8, 2)
            result["report_date"] = str(row.get("REPORT_DATE", ""))[:10]
            logger.info(f"资产负债表 {code}: 总资产={result.get('total_assets_yi')}亿")
    except Exception as e:
        logger.warning(f"资产负债表获取失败 {code}: {e}")

    # 2. 利润表
    try:
        data = _eastmoney_datacenter(
            "RPT_DMSK_FN_INCOME",
            columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,OPERATE_INCOME,PARENT_NETPROFIT,TOTAL_OPERATE_COST",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=1, sort_columns="REPORT_DATE", sort_types="-1",
            session=session,
        )
        if data:
            row = data[0]
            result["revenue_yi"] = round(float(row.get("OPERATE_INCOME", 0) or 0) / 1e8, 2)
            result["net_profit_yi"] = round(float(row.get("PARENT_NETPROFIT", 0) or 0) / 1e8, 2)
            result["operate_cost_yi"] = round(float(row.get("TOTAL_OPERATE_COST", 0) or 0) / 1e8, 2)
            logger.info(f"利润表 {code}: 营收={result.get('revenue_yi')}亿, 净利润={result.get('net_profit_yi')}亿")
    except Exception as e:
        logger.warning(f"利润表获取失败 {code}: {e}")

    # 3. 现金流量表
    try:
        data = _eastmoney_datacenter(
            "RPT_DMSK_FN_CASHFLOW",
            columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,NETCASH_OPERATE,CONSTRUCT_LONG_ASSET",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=1, sort_columns="REPORT_DATE", sort_types="-1",
            session=session,
        )
        if data:
            row = data[0]
            result["op_cash_yi"] = round(float(row.get("NETCASH_OPERATE", 0) or 0) / 1e8, 2)
            result["capex_yi"] = round(float(row.get("CONSTRUCT_LONG_ASSET", 0) or 0) / 1e8, 2)
            logger.info(f"现金流量表 {code}: 经营现金流={result.get('op_cash_yi')}亿")
    except Exception as e:
        logger.warning(f"现金流量表获取失败 {code}: {e}")

    # 4. 财务摘要（ROE、毛利率等）
    try:
        data = _eastmoney_datacenter(
            "RPT_LICO_FN_CPD",
            columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORTDATE,WEIGHTAVG_ROE,YSTZ,SJLTZ,XSMLL",
            filter_str=f'(SECURITY_CODE="{code}")',
            page_size=1, sort_columns="REPORTDATE", sort_types="-1",
            session=session,
        )
        if data:
            row = data[0]
            result["roe_pct"] = round(float(row.get("WEIGHTAVG_ROE", 0) or 0), 2)
            result["revenue_yoy_pct"] = round(float(row.get("YSTZ", 0) or 0), 2)
            result["net_profit_yoy_pct"] = round(float(row.get("SJLTZ", 0) or 0), 2)
            result["gross_margin_pct"] = round(float(row.get("XSMLL", 0) or 0), 2) if row.get("XSMLL") else 0
            logger.info(f"财务摘要 {code}: ROE={result.get('roe_pct')}%, 营收增长={result.get('revenue_yoy_pct')}%")
    except Exception as e:
        logger.warning(f"财务摘要获取失败 {code}: {e}")

    # 计算衍生指标
    if result.get("total_equity_yi") and result.get("net_profit_yi"):
        result["roe_calc_pct"] = round(result["net_profit_yi"] / result["total_equity_yi"] * 100, 2)
        # 如果财务摘要没有ROE，使用计算值
        if not result.get("roe_pct"):
            result["roe_pct"] = result["roe_calc_pct"]
    
    if result.get("total_assets_yi") and result.get("net_profit_yi"):
        result["roa_calc_pct"] = round(result["net_profit_yi"] / result["total_assets_yi"] * 100, 2)
        result["roa_pct"] = result["roa_calc_pct"]  # 映射到前端字段
    
    if result.get("revenue_yi") and result.get("operate_cost_yi"):
        gross = result["revenue_yi"] - result["operate_cost_yi"]
        result["gross_margin_calc_pct"] = round(gross / result["revenue_yi"] * 100, 2)
        # 如果财务摘要没有毛利率，使用计算值
        if not result.get("gross_margin_pct"):
            result["gross_margin_pct"] = result["gross_margin_calc_pct"]
    
    if result.get("revenue_yi") and result.get("net_profit_yi"):
        result["net_margin_pct"] = round(result["net_profit_yi"] / result["revenue_yi"] * 100, 2)
    
    if result.get("total_assets_yi") and result.get("total_liabilities_yi"):
        result["debt_ratio_pct"] = round(result["total_liabilities_yi"] / result["total_assets_yi"] * 100, 2)
    
    if result.get("op_cash_yi") and result.get("capex_yi"):
        result["free_cash_flow_yi"] = round(result["op_cash_yi"] - result["capex_yi"], 2)

    logger.info(f"财务指标汇总 {code}: 获取到 {len(result)} 个字段")
    return result


@router.get("/financial/{code}")
async def get_financial_metrics_api(code: str):
    """获取个股核心财务指标（AKShare）"""
    cached_key = f"financial_{code}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_financial_metrics, code)
        data_cache.put(cached_key, result, ttl=300)  # 财务数据5分钟缓存，支持切换股票
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"财务指标接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {}}


# ──────────────────────────────────────────────────────────
# 概念板块归属（百度股市通）
# ──────────────────────────────────────────────────────────

BAIDU_PAE_HEADERS = {
    "Host": "finance.pae.baidu.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/117.0.0.0",
    "Accept": "application/vnd.finance-web.v1+json",
    "Origin": "https://gushitong.baidu.com",
    "Referer": "https://gushitong.baidu.com/",
}


def _get_concept_blocks(code: str) -> dict:
    """百度股市通概念板块归属"""
    url = (
        f"https://finance.pae.baidu.com/api/getrelatedblock"
        f"?code={code}&market=ab"
        f"&typeCode=all&finClientType=pc"
    )
    try:
        r = requests.get(url, headers=BAIDU_PAE_HEADERS, timeout=10)
        d = r.json()
        if str(d.get("ResultCode", -1)) != "0":
            return {"industry": [], "concept": [], "region": [], "concept_tags": []}

        result = {"industry": [], "concept": [], "region": [], "concept_tags": []}
        for block in d.get("Result", []):
            block_type = block.get("type", "")
            for item in block.get("list", []):
                entry = {
                    "name": item.get("name", ""),
                    "change_pct": item.get("increase", ""),
                    "desc": item.get("desc", ""),
                }
                if "行业" in block_type:
                    result["industry"].append(entry)
                elif "概念" in block_type:
                    result["concept"].append(entry)
                    result["concept_tags"].append(entry["name"])
                elif "地域" in block_type:
                    result["region"].append(entry)
        return result
    except Exception as e:
        logger.warning(f"概念板块获取失败 {code}: {e}")
        return {"industry": [], "concept": [], "region": [], "concept_tags": []}


@router.get("/concept-blocks/{code}")
async def get_concept_blocks_api(code: str):
    """获取个股概念板块归属（百度）"""
    cached_key = f"concept_blocks_{code}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_concept_blocks, code)
        data_cache.put(cached_key, result, ttl=3600)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"概念板块接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": {"industry": [], "concept": [], "region": []}}


# ──────────────────────────────────────────────────────────
# 一致预期EPS（同花顺 basic）
# ──────────────────────────────────────────────────────────

def _get_eps_forecast(code: str) -> list[dict]:
    """同花顺一致预期EPS"""
    url = f"https://basic.10jqka.com.cn/new/{code}/worth.html"
    headers = {
        "User-Agent": UA,
        "Referer": "https://basic.10jqka.com.cn/",
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.encoding = "gbk"
        dfs = pd.read_html(r.text)
        result = []
        for df in dfs:
            cols = [str(c) for c in df.columns]
            if any("每股收益" in c or "均值" in c for c in cols):
                for _, row in df.iterrows():
                    result.append({
                        "year": str(row.iloc[0]) if len(row) > 0 else "",
                        "analyst_count": int(row.iloc[1]) if len(row) > 1 and pd.notna(row.iloc[1]) else 0,
                        "eps_min": float(row.iloc[2]) if len(row) > 2 and pd.notna(row.iloc[2]) else 0,
                        "eps_avg": float(row.iloc[3]) if len(row) > 3 and pd.notna(row.iloc[3]) else 0,
                        "eps_max": float(row.iloc[4]) if len(row) > 4 and pd.notna(row.iloc[4]) else 0,
                    })
                break
        return result
    except Exception as e:
        logger.warning(f"一致预期EPS获取失败 {code}: {e}")
        return []


@router.get("/eps-forecast/{code}")
async def get_eps_forecast_api(code: str):
    """获取一致预期EPS（同花顺）"""
    cached_key = f"eps_forecast_{code}"
    cached = data_cache.get(cached_key)
    if cached is not None:
        return {"code": 0, "msg": "success", "data": cached, "cached": True}
    try:
        result = await run_in_threadpool(_get_eps_forecast, code)
        data_cache.put(cached_key, result, ttl=86400)
        return {"code": 0, "msg": "success", "data": result, "cached": False}
    except Exception as e:
        logger.error(f"一致预期EPS接口异常: {e}")
        return {"code": 0, "msg": "数据暂不可用", "data": []}
