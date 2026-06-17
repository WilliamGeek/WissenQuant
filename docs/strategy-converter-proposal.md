# 策略生成与转换模块 — 技术方案报告

> 版本: V1.0
> 日期: 2026-06-10

---

## 一、需求概述

将现有【AI策略生成器】重构为【策略生成与转换】模块，保留原有AI生成功能，新增多平台策略代码转换能力。

## 二、目标平台技术调研

### 2.1 聚宽 JoinQuant
- **策略框架**: 事件驱动，`initialize(context)` + `handle_data(context, data)` 或 `run_daily`/`run_weekly`/`run_monthly`
- **股票代码**: `'000001.XSHE'`(深), `'000300.XSHG'`(沪), 聚宽独有后缀格式
- **核心API**:
  - 数据: `attribute_history()`, `get_bars()`, `get_price()`, `get_fundamentals()`
  - 交易: `order()`, `order_value()`, `order_target()`, `order_target_value()`
  - 设置: `set_benchmark()`, `set_option()`, `set_order_cost()`
- **特征**: `context.portfolio.positions`, `context.current_dt`, `g.security` 全局变量

### 2.2 PTrade (恒生)
- **策略框架**: 事件驱动，与聚宽高度相似
  - `initialize(context)` + `handle_data(context, data)` + `before_trading_start` + `after_trading_end`
  - 定时: `run_daily(context, func, time)`, `run_interval`
- **股票代码**: `'600519.SH'`(沪), `'000001.SZ'`(深), `.SS`/`.SZ` 后缀
- **核心API**:
  - 数据: `get_history()`, `get_snapshot()`, `get_fundamentals()`, `data.current()`
  - 交易: `order()`, `order_value()`, `order_target()`, `order_target_value()`, `order_market()`
  - 设置: `set_universe()`, `set_benchmark()`, `set_commission()`, `set_slippage()`
- **特征**: 与聚宽API设计高度一致，仅函数名和参数名有差异

### 2.3 QMT / miniQMT (迅投)
- **策略框架**: 双模式
  - **内置编辑器模式**: `init(ContextInfo)` + `handlebar(ContextInfo)` — 每根K线触发
  - **外部IDE模式**: `xtquant` SDK — `XtQuantTrader` + `xtdata` 异步事件驱动
- **股票代码**: `'600000.SH'`, `'000001.SZ'` 标准后缀格式
- **核心API**:
  - 数据: `xtdata.get_market_data()`, `xtdata.subscribe_quote()`
  - 交易: `trader.order_stock()`, `trader.query_stock_order()`
  - 回调: `on_stock_order()`, `on_stock_trade()`, `on_disconnected()`
- **特征**: Python 3.6-3.8 限制，C++/Python混合架构

### 2.4 QuantConnect
- **策略框架**: 类继承式 `QCAlgorithm`
  - `Initialize()`: 初始化，设置基准、数据订阅
  - `OnData(slice)`: 每个数据点触发
- **股票代码**: `ticker.Symbol` 格式，通过 `AddEquity()` 订阅
- **核心API**:
  - 数据: `History()`, `self.Securities[ticker].Price`
  - 交易: `self.SetHoldings()`, `self.MarketOrder()`, `self.LimitOrder()`
  - 指标: `self.SMA()`, `self.RSI()`, `self.MACD()`
- **特征**: 强类型C#风格Python，数据切片(slice)模型

### 2.5 Backtrader
- **策略框架**: 类继承式 `bt.Strategy`
  - `__init__()`: 初始化，定义指标
  - `next()`: 每根bar触发
  - `notify_order()`, `notify_trade()`: 订单/交易回调
- **股票代码**: 通过 `bt.feeds.PandasData` 或 `GenericCSVData` 加载
- **核心API**:
  - 数据: `self.datas[0].close[0]`, `self.getposition()`
  - 交易: `self.buy()`, `self.sell()`, `self.close()`
  - 指标: `bt.indicators.SMA()`, `bt.indicators.MACD()`
- **特征**: 纯Python，离线回测框架，数据需要本地CSV/DataFrame

### 2.6 QLib (本地)
- **策略框架**: 因子/模型驱动
  - `DataHandler` → `Dataset` → `Model` → `Strategy`
  - 与 WissenQuant 现有架构深度集成
- **股票代码**: `'SH600519'`, `'SZ000001'` 前缀格式
- **核心API**: 已在本系统中实现

## 三、平台API对照表

| 功能 | 聚宽 | PTrade | QMT内置 | QMT外部(xtquant) | QuantConnect | Backtrader |
|------|------|--------|---------|-------------------|--------------|------------|
| **初始化** | `initialize()` | `initialize()` | `init()` | `__init__` | `Initialize()` | `__init__()` |
| **主循环** | `handle_data()` | `handle_data()` | `handlebar()` | 自定义 | `OnData()` | `next()` |
| **数据获取** | `attribute_history()` | `get_history()` | `get_bar_data()` | `xtdata.get_market_data()` | `History()` | `self.datas[0].close[0]` |
| **买入** | `order()` / `order_value()` | `order()` / `order_value()` | `order_buy()` | `trader.order_stock()` | `self.MarketOrder()` | `self.buy()` |
| **卖出** | `order_target()` | `order_target()` | `order_sell()` | `trader.order_stock()` | `self.Liquidate()` | `self.sell()` |
| **获取持仓** | `context.portfolio.positions` | `get_position()` | `ContextInfo.hold()` | `trader.query_position()` | `self.Portfolio[ticker]` | `self.getposition()` |
| **获取现金** | `context.portfolio.cash` | `context.portfolio.cash` | `ContextInfo.cash` | `trader.query_asset()` | `self.Portfolio.Cash` | `self.broker.get_cash()` |
| **日志** | `log.info()` | `log.info()` | `print()` | `print()` | `self.Log()` | `self.log()` |
| **股票格式** | `000001.XSHE` | `000001.SZ` | `000001.SZ` | `000001.SZ` | `Ticker` | `DataFeed` |

## 四、架构设计方案对比

### 方案A: 本地映射脚本 + AST转换 (推荐)

```
策略源码 → Python AST解析 → 节点映射 → 目标平台代码模板
```

**核心架构**:
```
converters/
── base.py           # 抽象基类 CodeConverter
├── mapping.py        # API映射表定义
├── ast_visitor.py    # AST 节点转换器
── joinquant/        # 聚宽专用规则
├── ptrade/           # PTrade 专用规则
├── qmt/              # QMT 专用规则
── quantconnect/     # QC 专用规则
└── backtrader/       # BT 专用规则
```

**优点**:
- 转换速度快（纯本地，无网络延迟）
- 确定性高（相同输入必得相同输出）
- 无API调用成本
- 策略代码不离开本地，隐私安全
- 可扩展性强（新增平台只需添加映射规则）

**缺点**:
- 初期开发量大（需要为每个平台编写映射规则）
- 复杂策略（含自定义函数/类）转换准确率下降
- 需要维护大量映射表

**预估开发成本**: 约 40-60 人时

---

### 方案B: AI辅助转换

```
策略源码 → 构建Prompt → AI API → 目标平台代码 → 校验
```

**实现方式**:
利用现有的 AI 策略生成器后端，发送转换请求：
```
系统提示词: "你是一个量化交易代码转换专家。请将以下{源平台}策略代码转换为{目标平台}格式..."
用户提示词: 策略源码 + 源平台 + 目标平台
```

**优点**:
- 开发成本低（复用现有AI基础设施）
- 能理解复杂逻辑和语义
- 对不规则代码有较强容忍度
- 新增平台几乎零开发成本（只需更新Prompt）

**缺点**:
- 需要稳定的AI API连接
- 每次转换产生API调用成本
- 输出有随机性，需要后处理校验
- 策略代码会发送到AI服务器

**预估开发成本**: 约 15-25 人时

---

## 五、推荐方案：混合架构

**核心思路**: 方案A为主 + 方案B为降级

```
┌─────────────────────────────────────┐
│           转换请求                   │
└──────────────┬──────────────────────┘
               │
      ┌────────▼────────┐
      │  路由决策器       │
      │  (复杂度评估)      │
      └────┬──────┬─────┘
           │简单   │复杂
     ┌─────▼──┐ ┌▼──────┐
     │本地转换器│ │AI转换器│
     │(AST+映射)│ │(Prompt) │
     └────┬───┘ └─────┘
          │      │
          ▼      ▼
     ┌────────────────┐
     │   语法校验器      │
     │  (Pyflakes/AST) │
     └────────┬───────┘
              │
              ▼
     ┌────────────────
     │   转换结果       │
     └────────────────┘
```

**决策逻辑**:
1. 如果代码长度 < 200行 且 不含自定义类 → 走本地转换器
2. 如果包含复杂的类继承/装饰器/异步代码 → 走AI转换器
3. AI转换失败 → 降级到本地转换器（生成框架代码）

## 六、详细实施计划

### 第一阶段：基础设施 (10-15人时)
- [ ] 创建 `converters/` 目录结构
- [ ] 定义 `CodeConverter` 抽象基类
- [ ] 实现 `MappingRegistry` API映射表
- [ ] 实现 AST Visitor 基础框架

### 第二阶段：本地映射转换器 (20-30人时)
- [ ] 聚宽 ↔ PTrade（相似度最高，优先）
- [ ] 聚宽/PTrade ↔ QMT内置模式
- [ ] 聚宽/PTrade ↔ Backtrader
- [ ] QMT外部xtquant框架生成

### 第三阶段：AI转换器 (10-15人时)
- [ ] 创建 AI转换 Prompt 模板
- [ ] 实现 `AIConverter` 类
- [ ] 集成现有AI API调用

### 第四阶段：前端UI (10-15人时)
- [ ] 重构策略生成器页面布局
- [ ] 新增代码转换器UI组件
- [ ] 实现源/目标平台选择器
- [ ] 代码对比/预览功能

### 第五阶段：测试与优化 (10-15人时)
- [ ] 编写单元测试
- [ ] 端到端集成测试
- [ ] 性能优化

**总预估**: 60-90 人时

## 七、关键技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 代码解析方式 | Python AST + 正则辅助 | AST提供结构化，正则处理注释/字符串 |
| 映射表格式 | JSON配置文件 | 易维护、易扩展、无需重新编译 |
| AI模型选择 | 复用现有AI API | 零额外成本，已验证可用性 |
| 代码校验 | `pyflakes` + `ast.parse` | 纯Python语法检查，无需执行 |
| 股票格式转换 | 统一中间格式 → 目标格式 | 避免N×M的转换复杂度 |

## 八、风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| 平台API更新导致映射失效 | 中 | 中 | 映射表独立配置文件，更新仅需改JSON |
| AI转换输出不稳定 | 中 | 低 | 增加校验器 + 降级到本地转换 |
| 复杂策略转换准确率低 | 高 | 中 | 明确标注"需要手动调整"，提供转换报告 |
| QMT外部模式Python版本限制 | 低 | 低 | 仅生成框架代码，不执行 |

---

## 附录：各平台双均线策略示例

### 聚宽
```python
from jqdata import *
def initialize(context):
    g.security = '000001.XSHE'
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    run_daily(market_open, time='every_bar')

def market_open(context):
    close_data = attribute_history(g.security, 20, '1d', ['close'])
    ma5 = close_data['close'][-5:].mean()
    ma20 = close_data['close'].mean()
    if ma5 > ma20:
        order_value(g.security, context.portfolio.available_cash)
    elif ma5 < ma20 and context.portfolio.positions[g.security].closeable_amount > 0:
        order_target(g.security, 0)
```

### PTrade
```python
def initialize(context):
    g.security = '000001.SZ'
    set_benchmark('000300.SH')
    set_universe(g.security)
    run_daily(context, market_open, time='every_bar')

def market_open(context, data):
    df = get_history(g.security, 20, '1d', 'close', fq=None, include=False)
    ma5 = df['close'][-5:].mean()
    ma20 = df['close'].mean()
    if ma5 > ma20:
        order_value(g.security, context.portfolio.cash)
    elif ma5 < ma20 and get_position(g.security).amount > 0:
        order_target(g.security, 0)
```

### QMT内置
```python
#coding:gbk
def init(ContextInfo):
    ContextInfo.tradecode = "000001.SZ"
    ContextInfo.short = 5
    ContextInfo.long = 20

def handlebar(ContextInfo):
    close = ContextInfo.get_bar_data('close', ContextInfo.long)
    ma5 = close[-ContextInfo.short:].mean()
    ma20 = close.mean()
    if ma5 > ma20 and not ContextInfo.hold():
        ContextInfo.order_buy(ContextInfo.tradecode, 100)
    elif ma5 < ma20 and ContextInfo.hold():
        ContextInfo.order_sell(ContextInfo.tradecode, 100)
```

### Backtrader
```python
import backtrader as bt

class MAStrategy(bt.Strategy):
    params = (('short_period', 5), ('long_period', 20))

    def __init__(self):
        self.ma_short = bt.indicators.SMA(self.data.close, period=self.p.short_period)
        self.ma_long = bt.indicators.SMA(self.data.close, period=self.p.long_period)

    def next(self):
        if not self.position:
            if self.ma_short[0] > self.ma_long[0]:
                self.buy()
        elif self.ma_short[0] < self.ma_long[0]:
            self.close()
```
