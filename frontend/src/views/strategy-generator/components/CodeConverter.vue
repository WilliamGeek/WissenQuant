<template>
  <div class="code-converter">
    <!-- 转换设置 -->
    <div class="converter-settings">
      <h4 class="settings-title">
        <el-icon><Setting /></el-icon>
        转换设置
      </h4>
      <div class="platform-row">
        <div class="platform-item">
          <label class="platform-label">源平台：</label>
          <el-select v-model="sourcePlatform" placeholder="选择源平台" style="width: 100%">
            <el-option
              v-for="p in availablePlatforms"
              :key="p.value"
              :label="p.label"
              :value="p.value"
            />
          </el-select>
        </div>

        <div class="swap-icon" @click="swapPlatforms" title="交换源/目标平台">
          <el-icon :size="20"><DArrowRight /></el-icon>
        </div>

        <div class="platform-item">
          <label class="platform-label">目标平台：</label>
          <el-select v-model="targetPlatform" placeholder="选择目标平台" style="width: 100%">
            <el-option
              v-for="p in availablePlatforms"
              :key="p.value"
              :label="p.label"
              :value="p.value"
            />
          </el-select>
        </div>

        <div class="action-btns">
          <el-button
            type="primary"
            :loading="loading"
            :disabled="!canConvert || !sourceCode"
            @click="handleConvert"
          >
            <el-icon><MagicStick /></el-icon>
            开始转换
          </el-button>
          <el-button @click="loadExample">
            <el-icon><Download /></el-icon>
            加载示例
          </el-button>
          <el-button @click="handleClear">清 空</el-button>
        </div>
      </div>
    </div>

    <!-- 代码编辑区（左右布局） -->
    <el-row :gutter="16" style="margin-top: 16px">
      <!-- 左侧：源代码输入 -->
      <el-col :span="12">
        <div class="code-panel source-panel">
          <div class="panel-header">
            <el-icon><EditPen /></el-icon>
            <span class="panel-title">
              源代码 ({{ platformLabel(sourcePlatform) }})
            </span>
          </div>
          <div class="panel-body">
            <el-input
              v-model="sourceCode"
              type="textarea"
              :rows="20"
              placeholder="请输入要转换的策略代码..."
              class="code-textarea"
            />
          </div>
        </div>
      </el-col>

      <!-- 右侧：转换结果输出 -->
      <el-col :span="12">
        <div class="code-panel result-panel">
          <div class="panel-header">
            <el-icon><Finished /></el-icon>
            <span class="panel-title">
              转换结果 ({{ platformLabel(targetPlatform) }})
            </span>
            <div class="panel-actions">
              <el-button size="small" text @click="copyResult" :disabled="!convertedCode">
                <el-icon><DocumentCopy /></el-icon>
                复制代码
              </el-button>
              <el-button size="small" text @click="downloadResult" :disabled="!convertedCode">
                <el-icon><Download /></el-icon>
                下载
              </el-button>
            </div>
          </div>
          <div class="panel-body">
            <el-input
              v-if="convertedCode"
              v-model="convertedCode"
              type="textarea"
              :rows="20"
              readonly
              class="code-textarea"
            />
            <div v-else class="empty-result">
              <el-icon :size="48" color="#c0c4cc"><DArrowRight /></el-icon>
              <p class="empty-text">转换后的代码将在这里显示</p>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 错误提示 -->
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon style="margin-top: 16px" />

    <!-- 使用说明 -->
    <div class="usage-info">
      <el-row :gutter="20">
        <el-col :span="8">
          <h5 class="info-title">
            <el-icon><InfoFilled /></el-icon>
            支持的转换
          </h5>
          <ul class="info-list">
            <li>聚宽 ↔ PTrade/QMT/其他平台</li>
            <li>PTrade ↔ 聚宽/QMT/其他平台</li>
            <li>QMT ↔ 聚宽/PTrade/其他平台</li>
            <li>QuantConnect ↔ 其他平台</li>
            <li>Backtrader ↔ 其他平台</li>
            <li>QLib ↔ 所有平台</li>
            <li>BigQuant ↔ 所有平台</li>
          </ul>
        </el-col>
        <el-col :span="8">
          <h5 class="info-title">
            <el-icon><Setting /></el-icon>
            转换特性
          </h5>
          <ul class="info-list">
            <li>自动 API 映射和语法适配</li>
            <li>保持原有策略逻辑不变</li>
            <li>添加平台特定的配置</li>
            <li>生成可运行的代码框架</li>
          </ul>
        </el-col>
        <el-col :span="8">
          <h5 class="info-title">
            <el-icon><Warning /></el-icon>
            注意事项
          </h5>
          <ul class="info-list">
            <li>转换后请根据平台要求调整</li>
            <li>建议在目标平台测试运行</li>
            <li>复杂策略可能需要手动优化</li>
            <li>数据接口可能需要额外配置</li>
          </ul>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useConverterStore } from '@/store/useConverterStore'
import { CONVERTER_PLATFORMS } from '@/utils/constants'
import { ElMessage } from 'element-plus'
import {
  Setting, DArrowRight, MagicStick, Download,
  EditPen, Finished, DocumentCopy, InfoFilled, Warning,
} from '@element-plus/icons-vue'

const converterStore = useConverterStore()

// 平台选择
const sourcePlatform = ref('jq')
const targetPlatform = ref('ptrade')

// 代码
const sourceCode = ref('')
const convertedCode = computed(() => converterStore.convertedCode)
const loading = computed(() => converterStore.loading)
const error = computed(() => converterStore.error)

// 平台列表
const availablePlatforms = computed(() => {
  if (converterStore.platforms.length > 0) return converterStore.platforms
  return CONVERTER_PLATFORMS.map(p => ({
    value: p.value,
    label: p.label,
    description: p.description,
  }))
})

const canConvert = computed(() => {
  return sourcePlatform.value && targetPlatform.value &&
         sourcePlatform.value !== targetPlatform.value
})

function platformLabel(value: string): string {
  const p = CONVERTER_PLATFORMS.find(x => x.value === value)
  return p ? p.label : value
}

function swapPlatforms() {
  const temp = sourcePlatform.value
  sourcePlatform.value = targetPlatform.value
  targetPlatform.value = temp
}

async function handleConvert() {
  if (!sourceCode.value.trim()) {
    ElMessage.warning('请先输入要转换的策略代码')
    return
  }
  if (!canConvert.value) {
    ElMessage.warning('请选择不同的源平台和目标平台')
    return
  }
  await converterStore.convert({
    source_code: sourceCode.value,
    source_platform: sourcePlatform.value,
    target_platform: targetPlatform.value,
  })
  if (convertedCode.value) {
    ElMessage.success('转换完成')
  }
}

async function copyResult() {
  if (!convertedCode.value) return
  try {
    await navigator.clipboard.writeText(convertedCode.value)
    ElMessage.success('代码已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

function downloadResult() {
  if (!convertedCode.value) return
  const blob = new Blob([convertedCode.value], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  const ext = targetPlatform.value === 'qc' ? 'cs' : 'py'
  a.download = `strategy_${targetPlatform.value}.${ext}`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('文件已下载')
}

function handleClear() {
  sourceCode.value = ''
}

function loadExample() {
  sourceCode.value = EXAMPLE_CODES[sourcePlatform.value] || ''
  ElMessage.success('示例代码已加载')
}

const EXAMPLE_CODES: Record<string, string> = {
  jq: [
    'from jqdata import *',
    '',
    'def initialize(context):',
    "    g.security = '000001.XSHE'",
    "    set_benchmark('000300.XSHG')",
    "    set_option('use_real_price', True)",
    "    run_daily(market_open, time='every_bar')",
    '',
    'def market_open(context):',
    "    close_data = attribute_history(g.security, 20, '1d', ['close'])",
    "    ma5 = close_data['close'][-5:].mean()",
    "    ma20 = close_data['close'].mean()",
    '    if ma5 > ma20:',
    '        order_value(g.security, context.portfolio.available_cash)',
    "    elif ma5 < ma20 and context.portfolio.positions[g.security].closeable_amount > 0:",
    '        order_target(g.security, 0)',
  ].join('\n'),
  ptrade: [
    'def initialize(context):',
    "    g.security = '000001.SZ'",
    "    set_benchmark('000300.SH')",
    '    set_universe(g.security)',
    "    run_daily(context, market_open, time='every_bar')",
    '',
    'def market_open(context, data):',
    "    df = get_history(g.security, 20, '1d', 'close', fq=None, include=False)",
    "    ma5 = df['close'][-5:].mean()",
    "    ma20 = df['close'].mean()",
    '    if ma5 > ma20:',
    '        order_value(g.security, context.portfolio.cash)',
    '    elif ma5 < ma20 and get_position(g.security).amount > 0:',
    '        order_target(g.security, 0)',
  ].join('\n'),
  qmt: [
    '#coding:gbk',
    'def init(ContextInfo):',
    '    ContextInfo.tradecode = "000001.SZ"',
    '    ContextInfo.short = 5',
    '    ContextInfo.long = 20',
    '',
    'def handlebar(ContextInfo):',
    "    close = ContextInfo.get_bar_data('close', ContextInfo.long)",
    '    ma5 = close[-ContextInfo.short:].mean()',
    '    ma20 = close.mean()',
    '    if ma5 > ma20 and not ContextInfo.hold():',
    '        ContextInfo.order_buy(ContextInfo.tradecode, 100)',
    '    elif ma5 < ma20 and ContextInfo.hold():',
    '        ContextInfo.order_sell(ContextInfo.tradecode, 100)',
  ].join('\n'),
  xtquant: [
    'from xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback',
    'from xtquant import xtdata',
    'from xtquant.xttype import StockAccount',
    '',
    'class MyTrader(XtQuantTraderCallback):',
    '    def __init__(self):',
    '        super().__init__()',
    '',
    '    def on_stock_order(self, order):',
    '        print(f"Order: {order}")',
    '',
    '    def on_stock_trade(self, trade):',
    '        print(f"Trade: {trade}")',
    '',
    '# 初始化',
    'path = "D:/QMT/userdata_mini"',
    'session_id = 123456',
    'trader = XtQuantTrader(path, session_id)',
    'trader.register_callback(MyTrader())',
    'trader.start()',
    '',
    '# 订阅行情',
    'xtdata.subscribe_quote("000001.SZ", period="1d", count=20)',
    '',
    '# 获取数据',
    'data = xtdata.get_market_data(',
    "    field_list=['close'],",
    "    stock_list=['000001.SZ'],",
    "    period='1d',",
    '    count=20',
    ')',
    '',
    '# 交易',
    "acc = StockAccount('YOUR_ACCOUNT', 'STOCK')",
    'trader.order_stock(acc, "000001.SZ", 1101, 100, 1101, 0, "limit", 20.0)',
  ].join('\n'),
  qc: [
    'from AlgorithmImports import *',
    '',
    'class MAStrategy(QCAlgorithm):',
    '    def Initialize(self):',
    '        self.SetStartDate(2020, 1, 1)',
    '        self.SetEndDate(2024, 12, 31)',
    '        self.SetCash(100000)',
    '        self.symbol = self.AddEquity("000001", Resolution.Daily).Symbol',
    '        self.sma5 = self.SMA(self.symbol, 5, Resolution.Daily)',
    '        self.sma20 = self.SMA(self.symbol, 20, Resolution.Daily)',
    '',
    '    def OnData(self, slice):',
    '        if not self.sma5.IsReady or not self.sma20.IsReady:',
    '            return',
    '',
    '        if not self.Portfolio.Invested:',
    '            if self.sma5.Current.Value > self.sma20.Current.Value:',
    '                self.SetHoldings(self.symbol, 1.0)',
    '        else:',
    '            if self.sma5.Current.Value < self.sma20.Current.Value:',
    '                self.Liquidate()',
  ].join('\n'),
  bt: [
    'import backtrader as bt',
    '',
    'class MAStrategy(bt.Strategy):',
    "    params = (('short_period', 5), ('long_period', 20))",
    '',
    '    def __init__(self):',
    '        self.ma_short = bt.indicators.SMA(',
    '            self.data.close, period=self.p.short_period)',
    '        self.ma_long = bt.indicators.SMA(',
    '            self.data.close, period=self.p.long_period)',
    '        self.crossover = bt.indicators.CrossOver(self.ma_short, self.ma_long)',
    '',
    '    def next(self):',
    '        if self.crossover > 0:',
    '            if not self.position:',
    '                self.buy()',
    '        elif self.crossover < 0:',
    '            if self.position:',
    '                self.close()',
    '',
    "if __name__ == '__main__':",
    '    cerebro = bt.Cerebro()',
    '    data = bt.feeds.GenericCSVData(',
    "        dataname='data.csv',",
    '        datetime=0, open=1, high=2, low=3,',
    '        close=4, volume=5, openinterest=-1',
    '    )',
    '    cerebro.adddata(data)',
    '    cerebro.addstrategy(MAStrategy)',
    '    cerebro.run()',
    '    cerebro.plot()',
  ].join('\n'),
  qlib: [
    'import pandas as pd',
    'import numpy as np',
    '',
    '# 输入: df (OHLCV数据)',
    '# 输出: signals (买入1/卖出-1/无操作0)',
    '',
    "close = df['close']",
    'ma5 = close.rolling(window=5).mean()',
    'ma20 = close.rolling(window=20).mean()',
    '',
    'signals = pd.Series(0, index=df.index)',
    'signals[ma5 > ma20] = 1',
    'signals[ma5 < ma20] = -1',
    '',
    '# 输出信号',
    'signals',
  ].join('\n'),
  bq: [
    'from bigquant import bigtrader',
    'from bigquant import dai',
    '',
    '',
    'def initialize(context):',
    "    context.security = context.instruments[0]",
    '    # 设置手续费',
    '    from bigquant.finance.commission import PerOrder',
    '    context.set_commission(PerOrder(',
    '        buy_cost=0.0003, sell_cost=0.0013, min_cost=5.0,',
    '    ))',
    '',
    '',
    'def handle_data(context, data):',
    '    # 获取历史收盘价',
    '    df = dai.query(',
    '        "SELECT date, close FROM cn_stock_bar1d ',
    "        WHERE instrument = '{context.security}' ",
    '        ORDER BY date DESC LIMIT 20",',
    '    ).df()',
    '    df = df.sort_values("date")',
    '    ma5 = df["close"].tail(5).mean()',
    '    ma20 = df["close"].tail(20).mean()',
    '',
    '    pos = context.get_account_position(context.security)',
    '    if ma5 > ma20 and pos.amount == 0:',
    '        context.order_target_percent(context.security, 1.0)',
    '    elif ma5 < ma20 and pos.amount > 0:',
    '        context.order_target_percent(context.security, 0.0)',
    '',
    '',
    '# 启动回测',
    'performance = bigtrader.run(',
    '    market=bigtrader.Market.CN_STOCK,',
    '    frequency=bigtrader.Frequency.DAILY,',
    '    start_date="2023-01-01",',
    '    end_date="2024-12-31",',
    '    capital_base=100000,',
    '    instruments=["000001.SZ"],',
    '    benchmark="000300.SH",',
    '    initialize=initialize,',
    '    handle_data=handle_data,',
    ')',
    'print("夏普比率:", performance.summary["sharp_ratio"])',
  ].join('\n'),
}

onMounted(() => {
  converterStore.loadPlatforms()
})
</script>

<style lang="scss" scoped>
.code-converter {
  margin-top: 16px;
}

.converter-settings {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 16px 20px;
}

.settings-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

.platform-row {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.platform-item {
  flex: 1;
}

.platform-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 6px;
}

.swap-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  margin-top: 24px;
  border-radius: 50%;
  background: #ecf5ff;
  color: #409eff;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: #409eff;
    color: #fff;
  }
}

.action-btns {
  display: flex;
  gap: 8px;
  margin-top: 24px;
}

.code-panel {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  overflow: hidden;
  height: 520px;
  display: flex;
  flex-direction: column;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-bottom: 1px solid #ebeef5;
  flex-shrink: 0;
}

.panel-title {
  flex: 1;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.source-panel .panel-title {
  color: #409eff;
}

.result-panel .panel-title {
  color: #67c23a;
}

.panel-actions {
  display: flex;
  gap: 4px;
}

.panel-body {
  flex: 1;
  padding: 12px;
  overflow: hidden;
}

.code-textarea :deep(.el-textarea__inner) {
  height: 100% !important;
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  line-height: 1.6;
  border: none;
  border-radius: 4px;
  resize: none;
}

.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #c0c4cc;
}

.empty-text {
  font-size: 13px;
  margin-top: 12px;
}

.usage-info {
  margin-top: 16px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 16px 20px;
}

.info-title {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  margin: 0 0 8px 0;
}

.info-list {
  margin: 0;
  padding-left: 16px;
  font-size: 12px;
  color: #909399;
  line-height: 2;

  li {
    list-style: disc;
  }
}
</style>
