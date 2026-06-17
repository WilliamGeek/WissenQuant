<template>
  <div class="chart-analysis-page">
    <div class="page-header">
      <h2 class="page-title">图表分析</h2>
      <p class="page-desc">交互式K线图，支持多种技术指标叠加分析</p>
    </div>

    <div class="chart-toolbar">
      <StockSelector @selected="handleStockSelected" />
      <el-tooltip
        v-if="chartStore.mode !== 'index'"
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
      <el-checkbox-group v-model="chartStore.activeIndicators" class="indicator-group">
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
      <LoadingSpinner v-if="chartStore.loading" text="加载K线数据中..." />

      <EmptyState
        v-else-if="!chartStore.klineData.length"
        title="暂无K线数据"
        description="请在上方搜索并选择一只股票开始分析"
      />

      <div v-else class="chart-body">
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
            {{ formatPercent(chartStore.quote.change_pct) }}
          </span>
          <el-tag size="small" :type="adjustTagType" effect="plain" class="adjust-tag">
            {{ adjustLabel }}
          </el-tag>
        </div>

        <div class="chart-main-area">
          <div
            v-show="chartStore.klineData.length > 0"
            ref="chartDom"
            class="kline-chart"
          />

          <!-- 筹码分布面板 -->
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
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import type { ECharts } from 'echarts'
import { useChartStore, ADJUST_OPTIONS, type AdjustType } from '@/store/useChartStore'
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

const showChipPanel = computed(() => {
  return chartStore.activeIndicators.includes('chip') && chipData.value && chartStore.mode !== 'index'
})

// Sync select value with store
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

async function loadStockData(code: string) {
  if (!code) return
  // Reset adjust flag when loading new stock
  isAdjustInitialized.value = false
  await Promise.all([chartStore.loadKline(code), chartStore.loadQuote(code)])
  // After data loads, mark adjust as initialized so subsequent changes work
  isAdjustInitialized.value = true
  // Load chip data if indicator is active
  if (chartStore.activeIndicators.includes('chip')) {
    loadChipData(code, selectedDate.value || undefined)
  }
}

function loadFromRoute() {
  const code = route.query.code as string
  const name = route.query.name as string
  const type = route.query.type as string
  if (!code) return
  if (type === 'index') {
    chartStore.loadIndexKline(code, name || code)
  } else {
    loadStockData(code)
  }
}

function handleStockSelected(_code: string) {
  nextTick(() => chart?.resize())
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
  if (!chipChartDom.value || !chipData.value) {
    return
  }

  const data = chipData.value
  const priceLevels = data.price_levels || []
  
  if (priceLevels.length === 0) {
    return
  }

  // Sort by price ascending
  const sorted = [...priceLevels].sort((a, b) => a.price - b.price)
  const prices = sorted.map(p => p.price.toFixed(2))
  const ratios = sorted.map(p => p.ratio)

  // Color based on profit/loss relative to current price
  const colors = sorted.map(p => 
    p.price < data.current_price ? 'rgba(239, 83, 80, 0.7)' : 'rgba(38, 166, 154, 0.7)'
  )

  // Find the index closest to avg_cost for the dashed line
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
    grid: {
      left: 60,
      right: 20,
      top: 10,
      bottom: 10,
    },
    xAxis: {
      type: 'value',
      name: '占比(%)',
      nameLocation: 'middle',
      nameGap: 20,
      nameTextStyle: { fontSize: 10, color: '#999' },
      axisLabel: { fontSize: 10, color: '#999' },
      splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
    },
    yAxis: {
      type: 'category',
      data: prices,
      name: '价格',
      nameLocation: 'middle',
      nameGap: 40,
      nameTextStyle: { fontSize: 10, color: '#999' },
      axisLabel: { fontSize: 10, color: '#666' },
      splitLine: { show: false },
    },
    series: [
      {
        name: '筹码分布',
        type: 'bar',
        data: ratios.map((v, i) => ({
          value: v,
          itemStyle: { color: colors[i] },
        })),
        barWidth: '80%',
        markLine: {
          symbol: 'none',
          label: {
            formatter: `平均成本 ${data.avg_cost.toFixed(2)}`,
            position: 'insideEndTop',
            fontSize: 11,
            color: '#e6a23c',
          },
          lineStyle: {
            color: '#e6a23c',
            type: 'dashed',
            width: 2,
          },
          data: [{ yAxis: avgCostIdx }],
        },
      },
    ],
  }

  if (chipChart) {
    chipChart.dispose()
    chipChart = null
  }

  chipChart = echarts.init(chipChartDom.value)
  chipChart.setOption(option)
  setTimeout(() => chipChart?.resize(), 50)
}

async function handleAdjustChange() {
  // Skip initial @change event that fires on component mount
  if (!isAdjustInitialized.value) {
    isAdjustInitialized.value = true
    return
  }
  await chartStore.setAdjustType(chartStore.adjustType)
  nextTick(() => chart?.resize())
}

/**
 * 布局优化方案：
 * - 图例区：顶部固定 30px
 * - 主图区：图例下方，固定 280px，K线 + 叠加指标共用
 * - 子图区：主图下方，每个子图 100px + 16px 分隔间距
 * - 滑块区：底部 22px
 * - 每个子图独立 grid，添加 top/right/bottom/left 边框形成视觉隔离
 */
function buildOption() {
  const data = chartStore.klineData
  if (!data.length) return null

  const dates = data.map((d) => d.date)
  const candlestick = toCandlestickFormat(data)
  const volumes = data.map((d) => d.volume)
  const indicators = chartStore.activeIndicators
  const totalWidth = chartDom.value?.offsetWidth || 1000

  // ===== 布局常量（像素） =====
  const Y_LABEL = 55       // 左侧 Y 轴标签宽度
  const RIGHT_PAD = 12     // 右侧留白
  const LEGEND_H = 30      // 图例区高度
  const MAIN_TOP = 32      // 主图 grid.top（图例下方）
  const MAIN_H = 280       // 主图高度
  const SUB_H = 100        // 每个子图高度
  const SUB_GAP = 16       // 子图间距（提供清晰视觉分隔）
  const ZOOM_H = 22        // 底部滑块高度

  // ===== 子图排序（保持显示顺序） =====
  const subOrder = ['vol', 'macd', 'kdj', 'rsi', 'obv', 'wr', 'dmi', 'cci'] as const
  const activeSubs = subOrder.filter((k) => indicators.includes(k))
  const subCount = activeSubs.length

  // ===== 计算子图 top 位置 =====
  const mainGridTop = MAIN_TOP
  const mainGridH = MAIN_H
  const subTopBase = mainGridTop + mainGridH + SUB_GAP  // 第一个子图起点
  const subGrids = activeSubs.map((_, i) => ({
    top: subTopBase + i * (SUB_H + SUB_GAP),
    height: SUB_H,
  }))

  // ===== 主图系列（K线 + 叠加指标 MA/EMA/BOLL） =====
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
        lineStyle: { width: 1, color: colors[i] }, symbol: 'none', smooth: true,
      })
    })
    legendData.push('MA5', 'MA10', 'MA20', 'MA60')
  }
  if (indicators.includes('ema')) {
    const colors = ['#ff7043', '#66bb6a', '#5c6bc0']
    ;[6, 12, 26].forEach((p, i) => {
      mainSeries.push({
        name: `EMA${p}`, type: 'line', data: calcEMA(data, p),
        lineStyle: { width: 1, color: colors[i], type: 'dashed' }, symbol: 'none', smooth: true,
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

  // ===== 子图系列（每类指标独占一个 grid） =====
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
          { name: 'K', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: k, lineStyle: { width: 1, color: '#fdd835' }, symbol: 'none' },
          { name: 'D', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: d, lineStyle: { width: 1, color: '#42a5f5' }, symbol: 'none' },
          { name: 'J', type: 'line', xAxisIndex: gridIdx, yAxisIndex: gridIdx, data: j, lineStyle: { width: 1, color: '#ab47bc' }, symbol: 'none' },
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

  // ===== 组装 option =====
  return {
    backgroundColor: '#fff',
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { top: 2, left: 'center', height: LEGEND_H, data: legendData, type: 'scroll', itemWidth: 14 },
    grid: [
      // Grid 0: 主图
      { left: Y_LABEL, right: RIGHT_PAD, top: mainGridTop, height: mainGridH, borderColor: '#e0e0e0', borderWidth: 0, backgroundColor: '#fafbfc' },
      // Grid 1~N: 子图（每格带浅灰背景 + 上边框形成分隔线）
      ...subGrids.map((g) => ({
        left: Y_LABEL, right: RIGHT_PAD, top: g.top, height: g.height,
        backgroundColor: '#fafbfc',
        borderColor: '#ddd',
        borderWidth: 1,
        show: true,
      })),
    ],
    xAxis: [
      // XAxis 0: 主图（隐藏日期标签）
      { type: 'category', data: dates, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false }, axisLine: { show: false } },
      // XAxis 1~N: 子图（仅最后一个子图显示日期标签）
      ...activeSubs.map((_, i) => ({
        type: 'category', data: dates, gridIndex: i + 1,
        axisLabel: {
          show: i === subCount - 1,
          fontSize: 10,
          color: '#666',
          margin: 4,
        },
        axisTick: { show: i === subCount - 1 },
        axisLine: { show: true, lineStyle: { color: '#ddd' } },
      })),
    ],
    yAxis: [
      // YAxis 0: 主图
      { scale: true, gridIndex: 0, position: 'left', axisLabel: { fontSize: 10, color: '#666' }, splitLine: { lineStyle: { color: '#eee', type: 'dashed' } } },
      // YAxis 1~N: 子图
      ...activeSubs.map((key, i) => {
        const base = {
          gridIndex: i + 1, position: 'left',
          axisLabel: { fontSize: 10, color: '#666', margin: 2 },
          splitLine: { lineStyle: { color: '#eee', type: 'dashed' } },
        }
        if (key === 'rsi') return { ...base, min: 0, max: 100 }
        if (key === 'wr') return { ...base, min: -100, max: 0 }
        return base
      }),
    ],
    dataZoom: [
      {
        type: 'slider',
        xAxisIndex: Array.from({ length: subCount + 1 }, (_, i) => i),
        start: 70, end: 100,
        height: ZOOM_H - 2,
        bottom: 2,
        borderColor: '#ddd',
        backgroundColor: '#f5f5f5',
        fillerColor: 'rgba(64,158,255,0.15)',
        handleStyle: { color: '#409eff' },
        textStyle: { fontSize: 10 },
      },
      { type: 'inside', xAxisIndex: Array.from({ length: subCount + 1 }, (_, i) => i) },
    ],
    series: [...mainSeries, ...subSeries],
  }
}

function renderChart() {
  console.log('🎨 renderChart called', {
    hasDom: !!chartDom.value,
    klineLength: chartStore.klineData.length,
    activeIndicators: chartStore.activeIndicators,
  })
  
  if (!chartDom.value) {
    console.log(' renderChart: no chartDom')
    return
  }

  // 容器高度 = 图例 + 主图 + 子图区 + 滑块 + 底部留白
  const subCount = chartStore.activeIndicators.filter((i: string) =>
    ['vol', 'macd', 'kdj', 'rsi', 'obv', 'wr', 'dmi', 'cci'].includes(i)
  ).length
  const TOTAL_H = 32 + 280 + subCount * (100 + 16) + 22 + 4
  chartDom.value.style.height = `${TOTAL_H}px`

  const rect = chartDom.value.getBoundingClientRect()
  console.log('📐 chartDom dimensions:', { width: rect.width, height: rect.height })
  
  if (rect.width === 0 || rect.height === 0) {
    console.log(' renderChart: zero dimensions, retrying in 100ms...')
    setTimeout(renderChart, 100)
    return
  }

  const option = buildOption()
  console.log('🔧 buildOption result:', { hasOption: !!option })
  
  if (option) {
    // Dispose old chart and create new one
    if (chart) {
      chart.dispose()
      chart = null
    }
    
    console.log('📊 Creating new ECharts instance...')
    chart = echarts.init(chartDom.value)
    console.log('🎨 Setting chart option...')
    chart.setOption(option)
    
    // Add click handler for K-line date selection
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
    
    // Force resize after a tick
    setTimeout(() => {
      if (chart) {
        chart.resize()
        console.log('✅ Chart rendered and resized')
      }
    }, 50)
  } else {
    console.log('❌ renderChart: no option from buildOption')
  }
}

const handleResize = () => { chart?.resize() }

watch(
  [() => chartStore.klineData, () => chartStore.activeIndicators],
  () => {
    console.log(' watch triggered:', {
      klineLength: chartStore.klineData.length,
      indicators: chartStore.activeIndicators
    })
    nextTick(() => renderChart())
    // Load chip data when indicator toggled on
    if (chartStore.activeIndicators.includes('chip') && chartStore.currentCode) {
      loadChipData(chartStore.currentCode, selectedDate.value || undefined)
    }
  },
  { deep: true },
)

onMounted(() => {
  console.log('🚀 ChartAnalysis onMounted')
  window.addEventListener('resize', handleResize)
  loadFromRoute()
  nextTick(() => renderChart())
})

watch(() => route.query.code, (newCode) => {
  console.log('🔄 route.query.code changed:', newCode)
  if (!newCode) return
  const type = route.query.type as string
  const name = route.query.name as string
  if (type === 'index') {
    chartStore.loadIndexKline(newCode as string, name || newCode as string)
  } else {
    loadStockData(newCode as string)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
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
.adjust-select { width: 120px; flex-shrink: 0; }
.indicator-group { display: flex; flex-wrap: wrap; gap: 6px; }
.chart-container { background: #fff; border-radius: 8px; border: 1px solid #e4e7ed; }
.chart-body { padding: 16px 16px 0; }
.chart-main-area { display: flex; gap: 16px; align-items: flex-start; }
.quote-bar { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; padding: 0 4px; }
.quote-name { font-size: 16px; font-weight: 600; color: #303133; }
.quote-code { font-size: 12px; color: #909399; }
.quote-price { font-size: 20px; font-weight: 700; color: #303133; }
.quote-change { font-size: 14px; font-weight: 500; }
.adjust-tag { margin-left: auto; }
.kline-chart { min-height: 460px; flex: 1; min-width: 0; }
.help-icon { font-size: 12px; color: #909399; margin-left: 2px; cursor: help; }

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
