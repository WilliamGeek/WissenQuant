<template>
  <div class="chart-analysis-page">
    <div class="page-header">
      <h2 class="page-title">图表分析</h2>
      <p class="page-desc">交互式K线图，支持多种技术指标叠加分析</p>
    </div>

    <div class="chart-toolbar">
      <StockSelector @selected="handleStockSelected" />

      <!-- 图表类型下拉列表 -->
      <el-select
        v-model="chartTypeSelect"
        size="small"
        class="chart-type-select"
        @change="handleChartTypeChange"
      >
        <el-option
          v-for="opt in CHART_TYPE_OPTIONS"
          :key="opt.value"
          :label="opt.label"
          :value="opt.value"
        />
      </el-select>

      <el-tooltip
        v-if="chartStore.mode !== 'index' && !isMinuteChart"
        content="选择K线复权方式：不复权保持原始价格，前复权适合技术分析，后复权适合观察累计收益"
        placement="bottom"
        :show-after="300"
        effect="light"
        popper-class="adjust-tip"
      >
        <el-select v-model="adjustSelect" size="small" class="adjust-select" @change="handleAdjustChange">
          <el-option
            v-for="opt in ADJUST_OPTIONS"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          >
            <span>{{ opt.label }}</span>
          </el-option>
        </el-select>
      </el-tooltip>

      <el-checkbox-group v-if="!isMinuteChart" v-model="chartStore.activeIndicators" class="indicator-group">
        <el-tooltip
          v-for="ind in INDICATORS"
          :key="ind.value"
          :content="ind.description"
          placement="bottom"
          :show-after="300"
          effect="light"
          popper-class="indicator-tip"
        >
          <el-checkbox
            :label="ind.value"
            border
            size="small"
          >
            {{ ind.label }}
            <el-icon class="help-icon"><QuestionFilled /></el-icon>
          </el-checkbox>
        </el-tooltip>
      </el-checkbox-group>
    </div>

    <div class="chart-container">
      <!-- 使用 v-show 而非 v-if，保持 DOM 始终挂载 -->
      <LoadingSpinner v-show="chartStore.loading" :text="isMinuteChart ? '加载分时数据中...' : '加载K线数据中...'" />

      <EmptyState
        v-show="!chartStore.loading && !hasChartData"
        title="暂无数据"
        :description="isMinuteChart ? '分时数据不可用，请确认当前为交易时间' : '请在上方搜索并选择一只股票开始分析'"
      />

      <!-- chart-body 始终存在，只是 display:none 时不可见 -->
      <div v-show="!chartStore.loading && hasChartData" class="chart-body">
        <!-- 报价栏 -->
        <div v-if="chartStore.mode === 'index'" class="quote-bar">
          <span class="quote-name">{{ chartStore.currentName || '指数' }}</span>
          <span class="quote-code">{{ chartStore.currentCode }}</span>
          <el-tag size="small" type="warning" effect="plain" class="adjust-tag">指数</el-tag>
        </div>
        <div v-else-if="chartStore.quote" class="quote-bar">
          <span class="quote-name">{{ chartStore.quote.name }}</span>
          <span class="quote-code">{{ chartStore.quote.code }}</span>
          <span class="quote-price">{{ chartStore.quote.price.toFixed(2) }}</span>
          <span
            class="quote-change"
            :style="{ color: getChangeColor(chartStore.quote.change) }"
          >
            {{ formatQuoteChangePct(chartStore.quote.change_pct) }}
          </span>
          <el-tag v-if="!isMinuteChart" size="small" :type="adjustTagType" effect="plain" class="adjust-tag">
            {{ adjustLabel }}
          </el-tag>
          <el-tag v-else size="small" type="info" effect="plain" class="adjust-tag">分时</el-tag>
        </div>

        <!-- 图表容器：始终存在，通过 CSS 类控制布局 -->
        <div :class="['chart-layout', { 'minute-mode': isMinuteChart }]">
          <div class="chart-main-area">
            <!-- 唯一的 chartDom，始终挂载 -->
            <div ref="chartDom" class="kline-chart" />
          </div>

          <!-- 分时模式：集合竞价面板 -->
          <div v-if="isMinuteChart && chartStore.auctionData" class="auction-panel">
            <div class="auction-header">
              <h3>集合竞价</h3>
              <span class="auction-date">{{ chartStore.auctionData.date }}</span>
            </div>
            <div class="auction-metrics">
              <div class="auction-metric">
                <span class="metric-label">竞价价格</span>
                <span class="metric-value price">{{ chartStore.auctionData.price.toFixed(2) }}</span>
              </div>
              <div class="auction-metric">
                <span class="metric-label">竞价量</span>
                <span class="metric-value">{{ formatVolume(chartStore.auctionData.volume) }}</span>
              </div>
              <div class="auction-metric">
                <span class="metric-label">竞价金额</span>
                <span class="metric-value">{{ formatAmount(chartStore.auctionData.amount) }}</span>
              </div>
            </div>
          </div>

          <!-- K线模式：筹码分布面板 -->
          <div v-if="showChipPanel" class="chip-panel">
            <div class="chip-header">
              <div class="chip-title-row">
                <h3>筹码分布</h3>
                <span v-if="selectedDate" class="chip-date-label">截至：{{ selectedDate }}</span>
              </div>
              <div class="chip-metrics">
                <span class="chip-metric">
                  <span class="metric-label">平均成本</span>
                  <span class="metric-value">{{ chipData?.avg_cost?.toFixed(2) || '--' }}</span>
                </span>
                <span class="chip-metric">
                  <span class="metric-label">获利比例</span>
                  <span class="metric-value profit">{{ (chipData?.profit_ratio || 0).toFixed(1) }}%</span>
                </span>
                <span class="chip-metric">
                  <span class="metric-label">筹码集中度</span>
                  <span class="metric-value">{{ chipData?.concentration?.toFixed(2) || '--' }}%</span>
                </span>
                <span class="chip-metric">
                  <span class="metric-label">当前价</span>
                  <span class="metric-value current">{{ chipData?.current_price?.toFixed(2) || '--' }}</span>
                </span>
              </div>
            </div>
            <div ref="chipChartDom" class="chip-chart" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
defineOptions({ name: 'ChartAnalysis' })
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import type { ECharts } from 'echarts'
import { useChartStore, ADJUST_OPTIONS, CHART_TYPE_OPTIONS, type AdjustType, type ChartType } from '@/store/useChartStore'
import { INDICATORS } from '@/utils/constants'
import {
  calcMA,
  calcEMA,
  calcMACD,
  calcKDJ,
  calcRSI,
  calcBOLL,
  calcOBV,
  calcWR,
  calcDMI,
  calcCCI,
  toCandlestickFormat,
} from '@/utils/chartHelpers'
import { formatPercent, getChangeColor } from '@/utils/formatters'
import { getChipDistribution, type ChipDistributionData } from '@/api/stockData'
import { QuestionFilled } from '@element-plus/icons-vue'
import StockSelector from './components/StockSelector.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'

const route = useRoute()
const chartStore = useChartStore()
const chartDom = ref<HTMLDivElement | null>(null)
const chipChartDom = ref<HTMLDivElement | null>(null)
let chart: ECharts | null = null
let chipChart: ECharts | null = null
const isAdjustInitialized = ref(false)
const chipData = ref<ChipDistributionData | null>(null)
const selectedDate = ref<string | null>(null)

const isMinuteChart = computed(() => chartStore.chartType === 'minute' || chartStore.chartType === '5day')

const hasChartData = computed(() => {
  if (isMinuteChart.value) return chartStore.minuteData.length > 0
  return chartStore.klineData.length > 0
})

const showChipPanel = computed(() => {
  return chartStore.activeIndicators.includes('chip') && chipData.value && chartStore.mode !== 'index'
})

// Sync select value with store
const chartTypeSelect = computed<ChartType>({
  get: () => chartStore.chartType,
  set: (val: ChartType) => { chartStore.chartType = val },
})

const adjustSelect = computed<AdjustType>({
  get: () => chartStore.adjustType,
  set: (val: AdjustType) => { chartStore.adjustType = val },
})

const adjustLabel = computed(() => {
  const found = ADJUST_OPTIONS.find(o => o.value === chartStore.adjustType)
  return found ? found.label : ''
})

const adjustTagType = computed(() => {
  const map: Record<string, 'info' | 'primary' | 'success'> = {
    none: 'info',
    qfq: 'primary',
    hfq: 'success',
  }
  return map[chartStore.adjustType] || 'info'
})

function formatVolume(vol: number): string {
  if (vol >= 100000000) return (vol / 100000000).toFixed(2) + '亿'
  if (vol >= 10000) return (vol / 10000).toFixed(2) + '万'
  return vol.toFixed(0)
}

function formatAmount(amount: number): string {
  if (amount >= 100000000) return (amount / 100000000).toFixed(2) + '亿'
  if (amount >= 10000) return (amount / 10000).toFixed(2) + '万'
  return amount.toFixed(2)
}

// 行情涨跌幅（后端已返回百分比值，如 -0.71 表示 -0.71%）
function formatQuoteChangePct(value: number): string {
  const sign = value >= 0 ? '+' : ''
  return `${sign}${value.toFixed(2)}%`
}

async function loadStockData(code: string) {
  if (!code) return
  isAdjustInitialized.value = false
  if (chartStore.chartType === 'minute') {
    await Promise.all([chartStore.loadMinutes(code), chartStore.loadAuction(code), chartStore.loadQuote(code)])
  } else if (chartStore.chartType === '5day') {
    await Promise.all([chartStore.load5DayMinutes(code), chartStore.loadAuction(code), chartStore.loadQuote(code)])
  } else {
    await Promise.all([chartStore.loadKline(code), chartStore.loadQuote(code)])
  }
  isAdjustInitialized.value = true
  if (chartStore.activeIndicators.includes('chip') && chartStore.mode !== 'index') {
    loadChipData(code, selectedDate.value || undefined)
  }
  scheduleRender()
}

function loadFromRoute() {
  const code = route.query.code as string
  const name = route.query.name as string
  const type = route.query.type as string
  if (!code) return
  if (type === 'index') {
    chartStore.loadIndexKline(code, name || code)
  } else {
    // 如果是分时或5日模式，先设置 chartType
    if (type === 'minute') {
      chartStore.chartType = 'minute'
    } else if (type === '5day') {
      chartStore.chartType = '5day'
    }
    loadStockData(code)
  }
}

function handleStockSelected(code: string) {
  loadStockData(code)
}

async function handleChartTypeChange(type: ChartType) {
  if (!chartStore.currentCode) return
  await chartStore.setChartType(type)
  scheduleRender()
  if (chartStore.activeIndicators.includes('chip') && chartStore.currentCode && type !== 'minute' && type !== '5day') {
    loadChipData(chartStore.currentCode, selectedDate.value || undefined)
  }
}

async function loadChipData(code: string, endDate?: string) {
  if (!code || chartStore.mode === 'index') {
    chipData.value = null
    return
  }
  try {
    const res = await getChipDistribution(code, 365, chartStore.adjustType, endDate)
    if (res.code === 0 && res.data) {
      chipData.value = res.data
      nextTick(() => renderChipChart())
    } else {
      chipData.value = null
    }
  } catch (e) {
    console.error('获取筹码分布数据失败:', e)
    chipData.value = null
  }
}

function renderChipChart() {
  if (!chipChartDom.value || !chipData.value) return
  const data = chipData.value
  const priceLevels = data.price_levels || []
  if (priceLevels.length === 0) return

  const sorted = [...priceLevels].sort((a, b) => a.price - b.price)
  const prices = sorted.map(p => p.price.toFixed(2))
  const ratios = sorted.map(p => p.ratio)
  const colors = sorted.map(p =>
    p.price < data.current_price ? 'rgba(239, 83, 80, 0.7)' : 'rgba(38, 166, 154, 0.7)'
  )
  const avgCostIdx = sorted.reduce((closestIdx, p, idx, arr) => {
    return Math.abs(p.price - data.avg_cost) < Math.abs(arr[closestIdx].price - data.avg_cost) ? idx : closestIdx
  }, 0)

  const option = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any) => {
        const p = params[0]
        const isProfit = parseFloat(p.name) < data.current_price
        return `价格: ${p.name}<br/>占比: ${p.value.toFixed(2)}%<br/>${isProfit ? '盈利盘' : '套牢盘'}`
      },
    },
    grid: { left: 60, right: 20, top: 10, bottom: 10 },
    xAxis: {
      type: 'value', name: '占比(%)', nameLocation: 'middle', nameGap: 20,
      nameTextStyle: { fontSize: 10, color: '#999' },
      axisLabel: { fontSize: 10, color: '#999' },
      splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
    },
    yAxis: {
      type: 'category', data: prices, name: '价格', nameLocation: 'middle', nameGap: 40,
      nameTextStyle: { fontSize: 10, color: '#999' },
      axisLabel: { fontSize: 10, color: '#666' },
      splitLine: { show: false },
    },
    series: [{
      name: '筹码分布', type: 'bar',
      data: ratios.map((v, i) => ({ value: v, itemStyle: { color: colors[i] } })),
      barWidth: '80%',
      markLine: {
        symbol: 'none',
        label: { formatter: `平均成本 ${data.avg_cost.toFixed(2)}`, position: 'insideEndTop', fontSize: 11, color: '#e6a23c' },
        lineStyle: { color: '#e6a23c', type: 'dashed', width: 2 },
        data: [{ yAxis: avgCostIdx }],
      },
    }],
  }

  if (chipChart) { chipChart.dispose(); chipChart = null }
  chipChart = echarts.init(chipChartDom.value)
  chipChart.setOption(option)
  setTimeout(() => chipChart?.resize(), 50)
}

async function handleAdjustChange() {
  if (!isAdjustInitialized.value) { isAdjustInitialized.value = true; return }
  await chartStore.setAdjustType(chartStore.adjustType)
  nextTick(() => chart?.resize())
}

// ===== 分时图构建 =====
function buildMinuteOption() {
  const data = chartStore.minuteData
  if (!data.length) return null

  const times = data.map(d => d.time)
  const prices = data.map(d => d.price)
  const avgPrices = data.map(d => d.avg_price)
  const volumes = data.map(d => d.volume)

  // 计算涨跌颜色
  const preClose = chartStore.quote?.price ? chartStore.quote.price / (1 + chartStore.quote.change_pct / 100) : prices[0]
  const priceColor = prices[prices.length - 1] >= preClose ? '#ef5350' : '#26a69a'

  // 5日分时：计算合理的Y轴范围（排除异常值）
  const is5Day = chartStore.chartType === '5day'
  let yAxisMin: number | undefined
  let yAxisMax: number | undefined
  if (is5Day) {
    const validPrices = prices.filter(p => p != null && p > 0)
    if (validPrices.length > 0) {
      const minP = Math.min(...validPrices)
      const maxP = Math.max(...validPrices)
      const range = maxP - minP
      const padding = Math.max(range * 0.1, 1)
      yAxisMin = Math.floor((minP - padding) * 100) / 100
      yAxisMax = Math.ceil((maxP + padding) * 100) / 100
    }
  }

  // 5日分时：添加日期分隔线
  const markLines: any[] = []
  if (is5Day) {
    const dayBoundaries: number[] = []
    for (let i = 1; i < times.length; i++) {
      const prev = times[i - 1]
      const curr = times[i]
      // 检测日期变化（格式 "MM-DD HH:MM"）
      const prevDate = prev.split(' ')[0]
      const currDate = curr.split(' ')[0]
      if (prevDate !== currDate) {
        dayBoundaries.push(i)
      }
    }
    dayBoundaries.forEach(idx => {
      markLines.push({
        xAxis: idx,
        lineStyle: { color: '#ccc', type: 'dashed', width: 1 },
        label: { show: false },
      })
    })
  }

  return {
    backgroundColor: '#fff',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (params: any[]) => {
        let html = `<div style="font-weight:600;margin-bottom:4px">${params[0]?.axisValue || ''}</div>`
        params.forEach((p: any) => {
          if (p.seriesName === '成交量') {
            html += `<div>${p.seriesName}: ${formatVolume(p.value)}</div>`
          } else {
            html += `<div>${p.seriesName}: ${p.value?.toFixed(2) || '--'}</div>`
          }
        })
        return html
      },
    },
    legend: { top: 2, left: 'center', data: ['价格', '均价', '成交量'], itemWidth: 14 },
    grid: [
      { left: 55, right: 12, top: 32, height: 200 },
      { left: 55, right: 12, top: 250, height: 80 },
    ],
    xAxis: [
      { type: 'category', data: times, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false }, axisLine: { show: false } },
      {
        type: 'category', data: times, gridIndex: 1,
        axisLabel: {
          fontSize: 10, color: '#666',
          // 5日分时：只显示每个交易日的开盘时间标签
          interval: is5Day ? (index: number) => {
            const t = times[index] || ''
            return t.endsWith('09:31') || t.endsWith('09:30') || index === 0 || index === times.length - 1
          } : undefined,
        },
        axisTick: { show: true },
        axisLine: { show: true, lineStyle: { color: '#ddd' } },
      },
    ],
    yAxis: [
      {
        scale: true, gridIndex: 0, position: 'left',
        axisLabel: { fontSize: 10, color: '#666' },
        splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
        ...(yAxisMin !== undefined ? { min: yAxisMin, max: yAxisMax } : {}),
      },
      {
        gridIndex: 1, position: 'left',
        axisLabel: { fontSize: 10, color: '#666' },
        splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
      },
    ],
    series: [
      {
        name: '价格', type: 'line', data: prices,
        lineStyle: { width: 1.5, color: priceColor },
        symbol: 'none', smooth: false,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: priceColor === '#ef5350' ? 'rgba(239,83,80,0.15)' : 'rgba(38,166,154,0.15)' },
            { offset: 1, color: 'rgba(255,255,255,0)' },
          ]),
        },
        markLine: {
          symbol: 'none', silent: true,
          label: { show: false },
          lineStyle: { color: '#999', type: 'dashed', width: 1 },
          data: [
            { yAxis: preClose },
            ...markLines,
          ],
        },
      },
      {
        name: '均价', type: 'line', data: avgPrices,
        lineStyle: { width: 1, color: '#fdd835', type: 'dashed' },
        symbol: 'none', smooth: false,
      },
      {
        name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volumes,
        itemStyle: {
          color: (params: any) => {
            const idx = params.dataIndex
            if (idx > 0) return prices[idx] >= prices[idx - 1] ? '#ef5350' : '#26a69a'
            return prices[idx] >= preClose ? '#ef5350' : '#26a69a'
          },
        },
      },
    ],
  }
}

// ===== K线图构建 =====
function buildKlineOption() {
  const data = chartStore.klineData
  if (!data.length) return null

  const dates = data.map((d) => d.date)
  const candlestick = toCandlestickFormat(data)
  const volumes = data.map((d) => d.volume)
  const indicators = chartStore.activeIndicators

  const Y_LABEL = 55
  const RIGHT_PAD = 12
  const LEGEND_H = 30
  const MAIN_TOP = 32
  const MAIN_H = 280
  const SUB_H = 100
  const SUB_GAP = 16
  const ZOOM_H = 22

  const subOrder = ['vol', 'macd', 'kdj', 'rsi', 'obv', 'wr', 'dmi', 'cci'] as const
  const activeSubs = subOrder.filter((k) => indicators.includes(k))
  const subCount = activeSubs.length

  const mainGridTop = MAIN_TOP
  const mainGridH = MAIN_H
  const subTopBase = mainGridTop + mainGridH + SUB_GAP
  const subGrids = activeSubs.map((_, i) => ({
    top: subTopBase + i * (SUB_H + SUB_GAP),
    height: SUB_H,
  }))

  const mainSeries: any[] = [
    {
      name: 'K线', type: 'candlestick', data: candlestick,
      itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' },
    },
  ]
  const legendData: string[] = ['K线']

  if (indicators.includes('ma')) {
    const colors = ['#fdd835', '#42a5f5', '#ab47bc', '#66bb6a']
    ;[5, 10, 20, 60].forEach((p, i) => {
      mainSeries.push({
        name: `MA${p}`, type: 'line', data: calcMA(data, p),
        lineStyle: { width: 1, color: colors[i] },
        itemStyle: { color: colors[i] },
        symbol: 'none', smooth: true,
      })
    })
    legendData.push('MA5', 'MA10', 'MA20', 'MA60')
  }
  if (indicators.includes('ema')) {
    const colors = ['#ff7043', '#66bb6a', '#5c6bc0']
    ;[6, 12, 26].forEach((p, i) => {
      mainSeries.push({
        name: `EMA${p}`, type: 'line', data: calcEMA(data, p),
        lineStyle: { width: 1, color: colors[i], type: 'dashed' },
        itemStyle: { color: colors[i] },
        symbol: 'none', smooth: true,
      })
    })
    legendData.push('EMA6', 'EMA12', 'EMA26')
  }
  if (indicators.includes('boll')) {
    const { upper, middle, lower } = calcBOLL(data)
    mainSeries.push(
      { name: 'BOLL上轨', type: 'line', data: upper, lineStyle: { width: 1, color: '#90a4ae' }, symbol: 'none' },
      { name: 'BOLL中轨', type: 'line', data: middle, lineStyle: { width: 1, color: '#90a4ae', type: 'dashed' }, symbol: 'none' },
      { name: 'BOLL下轨', type: 'line', data: lower, lineStyle: { width: 1, color: '#90a4ae' }, symbol: 'none' },
    )
    legendData.push('BOLL上轨', 'BOLL中轨', 'BOLL下轨')
  }

  const subSeries: any[] = []
  activeSubs.forEach((key, gi) => {
    const gridIdx = gi + 1
    switch (key) {
      case 'vol': {
        subSeries.push({
          name: '成交量', type: 'bar', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: volumes,
          itemStyle: {
            color: (params: any) => {
              const c = data[params.dataIndex]
              return c?.close >= c?.open ? '#ef5350' : '#26a69a'
            },
          },
        })
        legendData.push('成交量')
        break
      }
      case 'macd': {
        const { diff, dea, macd } = calcMACD(data)
        subSeries.push(
          { name: 'DIF', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: diff, lineStyle: { width: 1, color: '#fdd835' }, symbol: 'none' },
          { name: 'DEA', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dea, lineStyle: { width: 1, color: '#42a5f5' }, symbol: 'none' },
          { name: 'MACD', type: 'bar', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: macd.map((v) => ({ value: v ?? 0, itemStyle: { color: (v ?? 0) >= 0 ? '#ef5350' : '#26a69a' } })) },
        )
        legendData.push('DIF', 'DEA', 'MACD')
        break
      }
      case 'kdj': {
        const { k, d, j } = calcKDJ(data)
        subSeries.push(
          { name: 'K', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: k, lineStyle: { width: 1, color: '#fdd835' }, itemStyle: { color: '#fdd835' }, symbol: 'none' },
          { name: 'D', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: d, lineStyle: { width: 1, color: '#42a5f5' }, itemStyle: { color: '#42a5f5' }, symbol: 'none' },
          { name: 'J', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: j, lineStyle: { width: 1, color: '#ab47bc' }, itemStyle: { color: '#ab47bc' }, symbol: 'none' },
        )
        legendData.push('K', 'D', 'J')
        break
      }
      case 'rsi': {
        const rsi = calcRSI(data)
        subSeries.push(
          { name: 'RSI', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: rsi, lineStyle: { width: 1, color: '#fdd835' }, symbol: 'none' },
          { name: '超买80', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => 80), lineStyle: { width: 0.5, color: '#ef5350', type: 'dashed' }, symbol: 'none', silent: true },
          { name: '超卖20', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => 20), lineStyle: { width: 0.5, color: '#26a69a', type: 'dashed' }, symbol: 'none', silent: true },
        )
        legendData.push('RSI', '超买80', '超卖20')
        break
      }
      case 'obv': {
        const obv = calcOBV(data)
        subSeries.push({ name: 'OBV', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: obv, lineStyle: { width: 1, color: '#42a5f5' }, symbol: 'none' })
        legendData.push('OBV')
        break
      }
      case 'wr': {
        const wr = calcWR(data)
        subSeries.push(
          { name: 'WR', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: wr, lineStyle: { width: 1, color: '#ef5350' }, symbol: 'none' },
          { name: '超买-20', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => -20), lineStyle: { width: 0.5, color: '#e6a23c', type: 'dashed' }, symbol: 'none', silent: true },
          { name: '超卖-80', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => -80), lineStyle: { width: 0.5, color: '#67c23a', type: 'dashed' }, symbol: 'none', silent: true },
        )
        legendData.push('WR', '超买-20', '超卖-80')
        break
      }
      case 'dmi': {
        const { pdi, mdi, adx, adxr } = calcDMI(data)
        subSeries.push(
          { name: 'PDI', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: pdi, lineStyle: { width: 1, color: '#ef5350' }, symbol: 'none' },
          { name: 'MDI', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: mdi, lineStyle: { width: 1, color: '#26a69a' }, symbol: 'none' },
          { name: 'ADX', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: adx, lineStyle: { width: 1.5, color: '#409eff' }, symbol: 'none' },
          { name: 'ADXR', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: adxr, lineStyle: { width: 1, color: '#909399', type: 'dashed' }, symbol: 'none' },
        )
        legendData.push('PDI', 'MDI', 'ADX', 'ADXR')
        break
      }
      case 'cci': {
        const cci = calcCCI(data)
        subSeries.push(
          { name: 'CCI', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: cci, lineStyle: { width: 1, color: '#fdd835' }, symbol: 'none', areaStyle: { color: 'rgba(253,216,53,0.06)' } },
          { name: '+100', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => 100), lineStyle: { width: 0.5, color: '#ef5350', type: 'dashed' }, symbol: 'none', silent: true },
          { name: '0轴', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => 0), lineStyle: { width: 0.5, color: '#999', type: 'dashed' }, symbol: 'none', silent: true },
          { name: '-100', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: dates.map(() => -100), lineStyle: { width: 0.5, color: '#26a69a', type: 'dashed' }, symbol: 'none', silent: true },
        )
        legendData.push('CCI', '+100', '0轴', '-100')
        break
      }
    }
  })

  return {
    backgroundColor: '#fff',
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { top: 2, left: 'center', height: LEGEND_H, data: legendData, type: 'scroll', itemWidth: 14 },
    grid: [
      { left: Y_LABEL, right: RIGHT_PAD, top: mainGridTop, height: mainGridH, borderColor: '#e0e0e0', borderWidth: 0, backgroundColor: '#fafbfc' },
      ...subGrids.map((g) => ({
        left: Y_LABEL, right: RIGHT_PAD, top: g.top, height: g.height,
        backgroundColor: '#fafbfc', borderColor: '#ddd', borderWidth: 1, show: true,
      })),
    ],
    xAxis: [
      { type: 'category', data: dates, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false }, axisLine: { show: false } },
      ...activeSubs.map((_, i) => ({
        type: 'category', data: dates, gridIndex: i + 1,
        axisLabel: { show: i === subCount - 1, fontSize: 10, color: '#666', margin: 4 },
        axisTick: { show: i === subCount - 1 },
        axisLine: { show: true, lineStyle: { color: '#ddd' } },
      })),
    ],
    yAxis: [
      { scale: true, gridIndex: 0, position: 'left', axisLabel: { fontSize: 10, color: '#666' }, splitLine: { lineStyle: { color: '#eee', type: 'dashed' } } },
      ...activeSubs.map((key, i) => {
        const base = {
          gridIndex: i + 1, position: 'left',
          axisLabel: { fontSize: 10, color: '#666', margin: 2 },
          splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
        }
        if (key === 'rsi') return { ...base, min: 0, max: 100 }
        if (key === 'wr') return { ...base, min: -100, max: 0 }
        if (key === 'kdj') return { ...base, min: 0, max: 100 }
        return base
      }),
    ],
    dataZoom: [
      {
        type: 'slider',
        xAxisIndex: Array.from({ length: subCount + 1 }, (_, i) => i),
        start: 70, end: 100,
        height: ZOOM_H - 2, bottom: 2,
        borderColor: '#ddd', backgroundColor: '#f5f5f5',
        fillerColor: 'rgba(64,158,255,0.15)',
        handleStyle: { color: '#409eff' },
        textStyle: { fontSize: 10 },
      },
      { type: 'inside', xAxisIndex: Array.from({ length: subCount + 1 }, (_, i) => i) },
    ],
    series: [...mainSeries, ...subSeries],
  }
}

let renderScheduled = false
let renderRetryTimer: number | null = null

function scheduleRender() {
  if (renderScheduled) return
  renderScheduled = true
  // 等待 Vue DOM 更新 + 浏览器布局完成
  nextTick(() => {
    setTimeout(() => {
      renderScheduled = false
      renderChart()
    }, 150)
  })
}

function renderChart(retryCount = 0) {
  // 清理之前的重试定时器
  if (renderRetryTimer) {
    clearTimeout(renderRetryTimer)
    renderRetryTimer = null
  }

  console.log(`[renderChart] 开始渲染, retryCount=${retryCount}, loading=${chartStore.loading}, isMinute=${isMinuteChart.value}`)

  if (chartStore.loading) {
    console.log('[renderChart] 数据加载中，跳过渲染')
    return
  }
  if (isMinuteChart.value && chartStore.minuteData.length === 0) {
    console.log('[renderChart] 分时数据为空，跳过渲染')
    return
  }
  if (!isMinuteChart.value && chartStore.klineData.length === 0) {
    console.log('[renderChart] K线数据为空，跳过渲染')
    return
  }

  if (!chartDom.value) {
    console.log('[renderChart] chartDom 未挂载')
    // DOM 还没挂载，稍后重试（最多 15 次，每次 100ms）
    if (retryCount < 15) {
      renderRetryTimer = window.setTimeout(() => {
        renderChart(retryCount + 1)
      }, 100)
    }
    return
  }

  // 检查容器是否有实际尺寸（v-show 隐藏时尺寸为 0）
  const width = chartDom.value.offsetWidth
  const height = chartDom.value.offsetHeight
  console.log(`[renderChart] chartDom 尺寸: ${width}x${height}`)

  if (width === 0) {
    console.log('[renderChart] 容器宽度为 0，等待可见')
    // 容器还不可见，等待可见后再渲染
    if (retryCount < 15) {
      renderRetryTimer = window.setTimeout(() => {
        renderChart(retryCount + 1)
      }, 100)
    }
    return
  }

  const isMinute = isMinuteChart.value
  const subCount = chartStore.activeIndicators.filter((i: string) =>
    ['vol', 'macd', 'kdj', 'rsi', 'obv', 'wr', 'dmi', 'cci'].includes(i)
  ).length

  const TOTAL_H = isMinute ? 360 : (32 + 280 + subCount * (100 + 16) + 22 + 4)
  chartDom.value.style.height = `${TOTAL_H}px`

  const option = isMinute ? buildMinuteOption() : buildKlineOption()
  if (!option) {
    console.log('[renderChart] buildOption 返回 null')
    return
  }

  console.log(`[renderChart] 初始化 ECharts, 数据量: ${isMinute ? chartStore.minuteData.length : chartStore.klineData.length}`)

  if (chart) { chart.dispose(); chart = null }
  chart = echarts.init(chartDom.value)
  chart.setOption(option)

  if (!isMinute) {
    chart.off('click')
    chart.on('click', (params: any) => {
      if (params.dataIndex !== undefined && chartStore.klineData[params.dataIndex]) {
        const date = chartStore.klineData[params.dataIndex].date
        selectedDate.value = date
        if (chartStore.activeIndicators.includes('chip') && chartStore.currentCode) {
          loadChipData(chartStore.currentCode, date)
        }
      }
    })
  }

  // 确保图表在容器尺寸变化时正确调整
  setTimeout(() => { if (chart) chart.resize() }, 100)
  console.log('[renderChart] 渲染完成')
}

const handleResize = () => { chart?.resize() }

// 监听 loading 状态变化，数据加载完成后触发渲染
watch(
  () => chartStore.loading,
  async (val) => {
    if (!val) {
      // 等待 Vue DOM 更新完成后再渲染
      await nextTick()
      scheduleRender()
    }
  },
)

watch(
  [() => chartStore.klineData, () => chartStore.minuteData, () => chartStore.activeIndicators],
  () => {
    scheduleRender()
    if (chartStore.activeIndicators.includes('chip') && chartStore.currentCode && !isMinuteChart.value) {
      loadChipData(chartStore.currentCode, selectedDate.value || undefined)
    }
  },
  { deep: true },
)

onMounted(() => {
  window.addEventListener('resize', handleResize)
  loadFromRoute()
})

watch(() => route.query.code, (newCode) => {
  if (!newCode) return
  const type = route.query.type as string
  const name = route.query.name as string
  if (type === 'index') {
    chartStore.loadIndexKline(newCode as string, name || newCode as string)
  } else {
    if (type === 'minute') {
      chartStore.chartType = 'minute'
    } else if (type === '5day') {
      chartStore.chartType = '5day'
    }
    loadStockData(newCode as string)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (renderRetryTimer) {
    clearTimeout(renderRetryTimer)
    renderRetryTimer = null
  }
  chart?.dispose()
  chart = null
  chipChart?.dispose()
  chipChart = null
})
</script>

<style lang="scss" scoped>
.chart-analysis-page { max-width: 1280px; }
.page-header { margin-bottom: 16px; }
.page-title { font-size: 20px; font-weight: 700; color: #303133; margin: 0 0 6px 0; }
.page-desc { font-size: 13px; color: #909399; margin: 0; }
.chart-toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.chart-type-select { width: 100px; flex-shrink: 0; }
.adjust-select { width: 120px; flex-shrink: 0; }
.indicator-group { display: flex; flex-wrap: wrap; gap: 6px; }
.chart-container { background: #fff; border-radius: 8px; border: 1px solid #e4e7ed; }
.chart-body { padding: 16px 16px 0; }
.chart-main-area { display: flex; gap: 16px; align-items: flex-start; flex: 1; min-width: 0; width: 100%; }
.quote-bar { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; padding: 0 4px; }
.quote-name { font-size: 16px; font-weight: 600; color: #303133; }
.quote-code { font-size: 12px; color: #909399; }
.quote-price { font-size: 20px; font-weight: 700; color: #303133; }
.quote-change { font-size: 14px; font-weight: 500; }
.adjust-tag { margin-left: auto; }
.kline-chart { min-height: 360px; flex: 1; min-width: 0; }
.help-icon { font-size: 12px; color: #909399; margin-left: 2px; cursor: help; }

// 图表布局
.chart-layout {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  width: 100%;
}

// 分时模式：横向布局（图表 + 集合竞价）
.chart-layout.minute-mode {
  flex-direction: row;
}

// K线模式：纵向布局（图表 + 筹码分布）
.chart-layout:not(.minute-mode) {
  flex-direction: column;
}

// 图表主区域：必须占满宽度
.chart-main-area {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  flex: 1;
  min-width: 0;
  width: 100%;
}

// 集合竞价面板
.auction-panel {
  width: 280px;
  flex-shrink: 0;
  padding: 12px;
  background: #fafbfc;
  border: 1px solid #e4e7ed;
  border-radius: 6px;

  .auction-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 12px;

    h3 {
      margin: 0;
      font-size: 15px;
      font-weight: 600;
      color: #303133;
    }

    .auction-date {
      font-size: 12px;
      color: #909399;
    }
  }

  .auction-metrics {
    display: flex;
    flex-direction: column;
    gap: 12px;

    .auction-metric {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid #f0f0f0;

      &:last-child {
        border-bottom: none;
      }

      .metric-label {
        font-size: 13px;
        color: #909399;
      }

      .metric-value {
        font-size: 15px;
        font-weight: 600;
        color: #303133;

        &.price {
          color: #ef5350;
          font-size: 18px;
        }
      }
    }
  }
}

// 筹码分布面板样式
.chip-panel {
  width: 320px;
  flex-shrink: 0;
  padding: 12px;
  background: #fafbfc;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  align-self: stretch;

  .chip-header {
    margin-bottom: 12px;

    .chip-title-row {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;

      h3 {
        margin: 0;
        font-size: 15px;
        font-weight: 600;
        color: #303133;
      }

      .chip-date-label {
        font-size: 12px;
        color: #409eff;
        font-weight: 500;
      }
    }

    .chip-metrics {
      display: flex;
      gap: 16px;

      .chip-metric {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;

        .metric-label {
          font-size: 11px;
          color: #909399;
        }

        .metric-value {
          font-size: 14px;
          font-weight: 600;
          color: #303133;

          &.profit {
            color: #ef5350;
          }

          &.current {
            color: #409eff;
          }
        }
      }
    }
  }

  .chip-chart {
    width: 100%;
    height: 300px;
  }
}
</style>

<style lang="scss">
.indicator-tip {
  max-width: 320px !important;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-line;
  color: #303133;
  padding: 10px 14px !important;
  border: 1px solid #e4e7ed !important;
  box-shadow: 0 4px 16px rgba(0,0,0,0.1) !important;
}
.adjust-tip {
  max-width: 300px !important;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-line;
  color: #303133;
  padding: 10px 14px !important;
  border: 1px solid #e4e7ed !important;
  box-shadow: 0 4px 16px rgba(0,0,0,0.1) !important;
}
</style>
