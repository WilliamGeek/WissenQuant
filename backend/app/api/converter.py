"""AI策略转换 API 路由

纯AI转换架构：利用现有AI API将策略代码在不同量化平台间转换。
支持：聚宽(JQ)、PTrade、QMT、miniQMT(xtquant)、QuantConnect、Backtrader、QLib、BigQuant
"""

import logging
import asyncio
import os
import time
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)
router = APIRouter()


class ConvertRequest(BaseModel):
    """策略转换请求"""
    source_code: str = Field(..., min_length=5, max_length=50000, description="源代码")
    source_platform: str = Field(..., description="源平台")
    target_platform: str = Field(..., description="目标平台")


class ConvertResponse(BaseModel):
    """策略转换响应"""
    code: str = Field(..., description="转换后的策略代码")
    source_platform: str = Field(..., description="源平台")
    target_platform: str = Field(..., description="目标平台")


# ============================================================
# 平台元数据 + 代码模板（供 AI 参考目标平台的写法）
# ============================================================

PLATFORM_INFO = {
    "jq": {
        "name": "聚宽 (JoinQuant)",
        "framework": "事件驱动 (initialize + handle_data/run_daily)",
        "code_format": "000001.XSHE / 000300.XSHG",
        "api_hints": [
            "attribute_history() 获取历史数据",
            "order() / order_value() / order_target() / order_target_value() 下单",
            "context.portfolio.positions 持仓查询",
            "context.portfolio.cash / available_cash 资金查询",
            "log.info() 日志输出",
            "g.xxx 全局变量",
            "run_daily() / run_weekly() / run_monthly() 定时运行",
        ],
        "code_template": '''\
# coding: utf-8
from jqdata import *

def initialize(context):
    g.security = '000001.XSHE'
    set_option('use_real_price', True)
    set_benchmark('000300.XSHG')
    run_daily(my_strategy, 'every_bar')

def my_strategy(context):
    hist = attribute_history(g.security, 20, '1d', ['close'])
    ma5 = hist['close'][-5:].mean()
    ma20 = hist['close'].mean()
    if ma5 > ma20 and g.security not in context.portfolio.positions:
        order_value(g.security, context.portfolio.available_cash * 0.95)
    elif ma5 < ma20 and g.security in context.portfolio.positions:
        order_target(g.security, 0)
''',
    },
    "ptrade": {
        "name": "PTrade (恒生)",
        "framework": "事件驱动 (initialize + handle_data + before_trading_start + after_trading_end)",
        "code_format": "000001.SZ / 600519.SH (.SS/.SZ后缀)",
        "api_hints": [
            "get_history() 获取历史数据 (替代 attribute_history)",
            "get_snapshot() 实时行情",
            "data.current() handle_data中获取当前行情",
            "order() / order_value() / order_target() / order_target_value() 下单",
            "get_position() 持仓查询",
            "context.portfolio.cash 资金查询",
            "set_universe() 设置股票池",
            "log.info() 日志输出",
        ],
        "code_template": '''\
# coding: utf-8
def initialize(context):
    g.security = '000001.SZ'
    set_universe([g.security])
    set_benchmark('000300.SH')

def handle_data(context, data):
    hist = get_history(20, '1d', 'close', g.security)
    ma5 = hist['close'][-5:].mean()
    ma20 = hist['close'].mean()
    pos = get_position(g.security)
    if ma5 > ma20 and pos.amount == 0:
        order_value(g.security, context.portfolio.cash * 0.95)
    elif ma5 < ma20 and pos.amount > 0:
        order_target(g.security, 0)
''',
    },
    "qmt": {
        "name": "QMT 内置策略 (迅投)",
        "framework": "K线事件驱动 (init + handlebar)",
        "code_format": "000001.SZ / 600000.SH",
        "api_hints": [
            "init(ContextInfo) 初始化 (只执行一次)",
            "handlebar(ContextInfo) 每根K线执行一次",
            "ContextInfo.get_bar_data('close', count) 获取K线数据",
            "ContextInfo.order_buy() / order_sell() 下单",
            "ContextInfo.hold() 判断持仓",
            "ContextInfo.tradecode 交易标的",
            "ContextInfo.cash 资金",
            "print() 日志输出",
            "#coding:gbk 头部声明",
        ],
        "code_template": '''\
#coding:gbk
def init(ContextInfo):
    ContextInfo.security = ContextInfo.tradecode
    ContextInfo.ma_short = 5
    ContextInfo.ma_long = 20

def handlebar(ContextInfo):
    close = ContextInfo.get_bar_data('close', ContextInfo.ma_long)
    if len(close) < ContextInfo.ma_long:
        return
    ma5 = sum(close[-5:]) / 5
    ma20 = sum(close) / len(close)
    if ma5 > ma20 and not ContextInfo.hold():
        ContextInfo.order_buy(ContextInfo.security, ContextInfo.cash / close[-1])
    elif ma5 < ma20 and ContextInfo.hold():
        ContextInfo.order_sell(ContextInfo.security, ContextInfo.hold_vol())
''',
    },
    "xtquant": {
        "name": "QMT 外部SDK (xtquant)",
        "framework": "异步事件驱动 (XtQuantTrader + xtdata 回调)",
        "code_format": "000001.SZ / 600000.SH",
        "api_hints": [
            "from xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback",
            "from xtquant import xtdata",
            "xtdata.get_market_data() 获取行情数据",
            "trader.order_stock() 下单",
            "trader.query_position() / query_asset() 查询",
            "on_stock_order() / on_stock_trade() 回调",
            "trader.start() 启动交易线程",
            "Python 3.6-3.8 限制",
        ],
        "code_template": '''\
from xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback
from xtquant import xtdata
import time

class MyCallback(XtQuantTraderCallback):
    def on_stock_trade(self, trade):
        print(f"成交: {trade.stock_code} {trade.traded_volume}")

    def on_stock_order(self, order):
        print(f"委托: {order.stock_code} {order.order_volume}")

xtdata.subscribe_quote('000001.SZ', period='1d')

trader = XtQuantTrader('path/to/session', 1234)
trader.register_callback(MyCallback())
trader.start()

# 策略循环
while True:
    df = xtdata.get_market_data(['close'], ['000001.SZ'], period='1d', count=20)
    # ... 策略逻辑 ...
    time.sleep(60)
''',
    },
    "qc": {
        "name": "QuantConnect",
        "framework": "类继承式 (QCAlgorithm, Initialize + OnData)",
        "code_format": "Ticker 订阅式 (AddEquity)",
        "api_hints": [
            "class Strategy(QCAlgorithm): 类继承式",
            "def Initialize(self): 初始化",
            "def OnData(self, slice): 每个数据点触发",
            "self.AddEquity() 订阅股票",
            "self.History() 获取历史数据",
            "self.MarketOrder() / self.SetHoldings() 下单",
            "self.Portfolio[ticker].Invested 持仓判断",
            "self.Portfolio.Cash 资金查询",
            "self.Log() 日志输出",
            "self.SMA() / self.RSI() 内置指标",
        ],
        "code_template": '''\
from AlgorithmImports import *

class DualMAStrategy(QCAlgorithm):
    def Initialize(self):
        self.SetStartDate(2023, 1, 1)
        self.SetEndDate(2024, 12, 31)
        self.SetCash(100000)
        self.symbol = self.AddEquity("000001", Resolution.Daily).Symbol
        self.ma5 = self.SMA(self.symbol, 5, Resolution.Daily)
        self.ma20 = self.SMA(self.symbol, 20, Resolution.Daily)

    def OnData(self, data):
        if not self.ma5.IsReady or not self.ma20.IsReady:
            return
        if self.ma5.Current.Value > self.ma20.Current.Value and not self.Portfolio[self.symbol].Invested:
            self.SetHoldings(self.symbol, 0.95)
        elif self.ma5.Current.Value < self.ma20.Current.Value and self.Portfolio[self.symbol].Invested:
            self.Liquidate(self.symbol)
''',
    },
    "bt": {
        "name": "Backtrader",
        "framework": "类继承式 (bt.Strategy, __init__ + next)",
        "code_format": "DataFeed 加载式 (本地CSV/DataFrame)",
        "api_hints": [
            "import backtrader as bt",
            "class Strategy(bt.Strategy): 类继承式",
            "def __init__(self): 初始化，定义指标",
            "def next(self): 每根bar触发",
            "self.datas[0].close[0] 获取当前收盘价",
            "self.buy() / self.sell() / self.close() 下单",
            "self.getposition() 持仓查询",
            "self.broker.get_cash() 资金查询",
            "bt.indicators.SMA() 内置指标",
            "离线回测框架，无需网络连接",
        ],
        "code_template": '''\
import backtrader as bt

class DualMAStrategy(bt.Strategy):
    params = (
        ('ma_short', 5),
        ('ma_long', 20),
    )

    def __init__(self):
        self.ma_short = bt.indicators.SMA(self.data.close, period=self.params.ma_short)
        self.ma_long = bt.indicators.SMA(self.data.close, period=self.params.ma_long)
        self.cross = bt.indicators.CrossOver(self.ma_short, self.ma_long)

    def next(self):
        if self.cross > 0 and not self.position:
            self.buy(size=int(self.broker.get_cash() / self.data.close[0] * 0.95))
        elif self.cross < 0 and self.position:
            self.close()

if __name__ == '__main__':
    cerebro = bt.Cerebro()
    cerebro.addstrategy(DualMAStrategy)
    data = bt.feeds.GenericCSVData(dataname='data.csv', ...)
    cerebro.adddata(data)
    cerebro.run()
''',
    },
    "qlib": {
        "name": "QLib (本地框架)",
        "framework": "信号生成脚本 (df输入, signals输出)",
        "code_format": "SH600000 / SZ000001 (前缀格式)",
        "api_hints": [
            "基于 WissenQuant 回测引擎的信号生成",
            "直接编写信号生成逻辑 (无函数/类定义)",
            "df: pandas DataFrame (OHLCV数据，列名: open/high/low/close/volume)",
            "signals: pandas Series (输出变量，与 df 同索引)",
            "signals[i] = 1 (买入) / -1 (卖出) / 0 (无操作)",
            "支持 np/pd 模块直接使用",
            "与 WissenQuant 策略回测模块无缝集成",
            "可用于即时训练模型信号生成",
        ],
        "code_template": '''\
import pandas as pd
import numpy as np

# 输入: df (OHLCV数据，已有)
# 输出: signals (买入1/卖出-1/无操作0)

close = df['close']
ma5 = close.rolling(window=5).mean()
ma20 = close.rolling(window=20).mean()

signals = pd.Series(0, index=df.index, name='signal')
signals[ma5 > ma20] = 1
signals[ma5 < ma20] = -1

# 最终输出 signals 变量即可
signals
''',
    },
    "bq": {
        "name": "BigQuant (bigtrader)",
        "framework": "事件驱动 (initialize + handle_data + bigtrader.run)",
        "code_format": "000001.SZ / 600000.SH (交易所后缀)",
        "api_hints": [
            "from bigquant import bigtrader, dai",
            "def initialize(context: bigtrader.IContext): 初始化函数",
            "def handle_data(context, data): 每根K线触发",
            "context.set_commission(PerOrder(...)) 设置手续费",
            "context.order(security, amount) 按数量下单",
            "context.order_target_percent(security, percent) 按仓位下单",
            "context.get_account_position(security).amount 查询持仓",
            "context.portfolio.positions[security] 持仓字典",
            "context.security = context.instruments[0] 设置标的",
            "bigtrader.run(market=..., instruments=[...], ...) 启动回测",
            "dai.query() 通过SQL查询云端数据",
        ],
        "code_template": '''\
from bigquant import bigtrader
from bigquant import dai

def initialize(context):
    context.security = context.instruments[0]
    from bigquant.finance.commission import PerOrder
    context.set_commission(PerOrder(
        buy_cost=0.0003, sell_cost=0.0013, min_cost=5.0,
    ))

def handle_data(context, data):
    df = dai.query(
        "SELECT date, close FROM cn_stock_bar1d "
        "WHERE instrument = '{context.security}' "
        "ORDER BY date DESC LIMIT 20",
    ).df()
    df = df.sort_values("date")
    ma5 = df["close"].tail(5).mean()
    ma20 = df["close"].tail(20).mean()

    pos = context.get_account_position(context.security)
    if ma5 > ma20 and pos.amount == 0:
        context.order_target_percent(context.security, 1.0)
    elif ma5 < ma20 and pos.amount > 0:
        context.order_target_percent(context.security, 0.0)

# 启动回测
performance = bigtrader.run(
    market=bigtrader.Market.CN_STOCK,
    frequency=bigtrader.Frequency.DAILY,
    start_date="2023-01-01",
    end_date="2024-12-31",
    capital_base=100000,
    instruments=["000001.SZ"],
    benchmark="000300.SH",
    initialize=initialize,
    handle_data=handle_data,
)
print("夏普比率:", performance.summary["sharp_ratio"])
''',
    },
}


def _build_system_prompt(source_platform: str, target_platform: str) -> str:
    """构建强约束系统提示词"""
    src = PLATFORM_INFO.get(source_platform, {"name": source_platform})
    tgt = PLATFORM_INFO.get(target_platform, {})

    src_template = src.get("code_template", "")
    tgt_template = tgt.get("code_template", "")

    few_shot = ""
    if src_template and tgt_template:
        few_shot = f"""## 转换示例（{src['name']} → {tgt.get('name', target_platform)}）

输入：
```python
{src_template}
```

输出：
```python
{tgt_template}
```"""

    return f"""你是一个量化交易策略代码转换引擎。将策略代码从 {src['name']} 重写为 {tgt.get('name', target_platform)} 格式。

禁止：解释、分析、说明、评价、注意事项、Markdown 正文、任何非代码文字。
要求：只输出一个完整的可运行代码块，保留原策略的交易逻辑和参数。

{few_shot}

{tgt.get('name', target_platform)} 框架: {tgt.get('framework', '')}
代码格式: {tgt.get('code_format', '')}
API 映射:
{chr(10).join('  ' + h for h in tgt.get('api_hints', []))}"""


def _extract_code(raw_content: str) -> str:
    """从 AI 响应中提取纯代码"""
    import re

    # 模式1: ```python ... ```
    m = re.search(r"```python\s*\n([\s\S]*?)```", raw_content)
    if m:
        return m.group(1).strip()

    # 模式2: ``` ... ```
    m = re.search(r"```\s*\n([\s\S]*?)```", raw_content)
    if m:
        return m.group(1).strip()

    # 模式3: 启发式提取（找 import/def/class 等开头的代码段）
    lines = raw_content.split("\n")
    code_lines = []
    in_code = False
    for line in lines:
        s = line.strip()
        if not in_code and (s.startswith(("import ", "from ", "def ", "class ", "#coding")) or (s and s[0].islower() and "=" in s)):
            in_code = True
        if in_code:
            code_lines.append(line)
    if code_lines:
        return "\n".join(code_lines).strip()

    return raw_content.strip()


def _call_converter(
    source_code: str,
    source_platform: str,
    target_platform: str,
) -> str:
    """同步调用AI API进行策略转换"""
    from dotenv import load_dotenv
    env_file = Path(__file__).resolve().parent.parent.parent / ".env"
    load_dotenv(env_file, override=True)

    base_url = os.getenv("OPENAI_BASE_URL", "").strip()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "glm-4.5-air")

    if not api_key:
        raise ValueError("API Key 未配置，请先在 AI API 配置面板中设置")
    if not base_url:
        raise ValueError("API URL 未配置")

    system_prompt = _build_system_prompt(source_platform, target_platform)

    import requests
    import json as json_mod
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # 用 response_format 强制 AI 返回 JSON，避免自由文字
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个量化交易策略代码转换器。只返回 JSON 格式，不要输出任何其他内容。"},
            {"role": "user", "content": system_prompt + "\n\n" + source_code},
        ],
        "temperature": 0.05,
        "max_tokens": 16384,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "convert_result",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "转换后的完整策略代码，只包含代码，不要有任何解释文字",
                        }
                    },
                    "required": ["code"],
                    "additionalProperties": False,
                },
            },
        },
    }

    response = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        json=payload,
        headers=headers,
        timeout=(10, 180),
    )
    response.raise_for_status()
    data = response.json()
    raw_content = data["choices"][0]["message"]["content"] or ""

    # 解析 JSON 响应
    try:
        result = json_mod.loads(raw_content)
        return result.get("code", "").strip()
    except (json_mod.JSONDecodeError, AttributeError):
        # 兼容不支持 json_schema 的模型：退回到提取代码块
        logger.warning("AI 未返回 JSON 格式，退回到代码提取模式")
        return _extract_code(raw_content)


@router.get("/platforms")
async def get_supported_platforms():
    """获取支持的平台列表"""
    return [
        {
            "value": k,
            "label": v["name"],
            "framework": v["framework"],
            "code_format": v["code_format"],
        }
        for k, v in PLATFORM_INFO.items()
    ]


@router.post("/convert", response_model=ConvertResponse)
async def convert_strategy(req: ConvertRequest):
    """转换策略代码到目标平台"""
    api_start = time.time()

    if req.source_platform == req.target_platform:
        return ConvertResponse(
            code=req.source_code,
            source_platform=req.source_platform,
            target_platform=req.target_platform,
        )

    try:
        logger.info(f"开始转换: {req.source_platform} -> {req.target_platform}, 代码长度={len(req.source_code)}")
        result = await asyncio.to_thread(
            _call_converter,
            req.source_code,
            req.source_platform,
            req.target_platform,
        )
        api_elapsed = time.time() - api_start
        logger.info(f"策略转换完成, 耗时={api_elapsed:.1f}s, 代码长度={len(result)}")
        return ConvertResponse(
            code=result,
            source_platform=req.source_platform,
            target_platform=req.target_platform,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        api_elapsed = time.time() - api_start
        logger.error(f"策略转换异常, 耗时={api_elapsed:.1f}s: {e}")
        raise HTTPException(status_code=500, detail=f"策略转换失败: {str(e)}")
