<template>
  <el-card class="prediction-chart-card" shadow="hover">
    <template #header>
      <div class="card-header-row">
        <span class="card-title">预测结果</span>
        <div class="header-right">
          <el-button-group v-if="predictions.length > 0 && historicalKlines.length > 0" size="small" class="period-btns">
            <el-button :type="zoomPeriod === '1M' ? 'primary' : ''" @click="setZoom('1M')">1月</el-button>
            <el-button :type="zoomPeriod === '3M' ? 'primary' : ''" @click="setZoom('3M')">3月</el-button>
            <el-button :type="zoomPeriod === '6M' ? 'primary' : ''" @click="setZoom('6M')">6月</el-button>
            <el-button :type="zoomPeriod === '1Y' ? 'primary' : ''" @click="setZoom('1Y')">1年</el-button>
            <el-button :type="zoomPeriod === 'ALL' ? 'primary' : ''" @click="setZoom('ALL')">全部</el-button>
          </el-button-group>
          <span v-if="result?.inference_time_ms" class="inference-time">
            {{ result.inference_time_ms }}ms · VRAM {{ result.vram_used_mb }}MB
          </span>
        </div>
      </div>
    </template>

    <!-- Loading -->
    <div v-if="loading" class="status-container">
      <el-icon class="is-loading" :size="32"><Loading /></el-icon>
      <p>模型推理中...</p>
    </div>

    <!-- Error -->
    <div v-else-if="chartError" class="status-container">
      <el-result icon="error" title="图表渲染失败" :sub-title="chartError">
        <template #extra>
          <el-button type="primary" @click="retryRender">重试渲染</el-button>
        </template>
      </el-result>
    </div>

    <div v-else-if="externalError" class="status-container">
      <el-result icon="error" title="预测失败" :sub-title="externalError">
        <template #extra>
          <el-button type="primary" @click="emit('retry')">重试</el-button>
        </template>
      </el-result>
    </div>

    <!-- Empty -->
    <div v-else-if="predictions.length === 0" class="status-container">
      <el-result icon="info" title="暂无预测结果" sub-title="请在左侧输入K线数据并点击预测按钮" />
    </div>

    <!-- Chart + Table -->
    <template v-else>
      <div ref="chartDom" class="chart-container" />
      <el-table :data="predictions.slice(0, 10)" size="small" stripe class="result-table">
        <el-table-column type="index" label="#" width="40" />
        <el-table-column prop="open" label="开盘" width="80" :formatter="fmtNum" />
        <el-table-column prop="high" label="最高" width="80" :formatter="fmtNum" />
        <el-table-column prop="low" label="最低" width="80" :formatter="fmtNum" />
        <el-table-column prop="close" label="收盘" width="80" :formatter="fmtNum" />
        <el-table-column prop="volume" label="成交量" min-width="100" :formatter="fmtVol" />
      </el-table>
      <div v-if="predictions.length > 10" class="more-hint">
        仅显示前10条，共 {{ predictions.length }} 条预测
      </div>
    </template>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount, nextTick, computed } from 'vue'
import * as echarts from 'echarts'
import type { ECharts } from 'echarts'
import type { KronosPredictResponse, PredictionRecord, KlineDataPoint } from '@/types/kronos'

const props = defineProps<{
  loading: boolean
  predictions: PredictionRecord[]
  historicalKlines: KlineDataPoint[]
  historicalDates: string[]
  result: KronosPredictResponse | null
  error: string | null
}>()

const emit = defineEmits<{ retry: [] }>()

const chartDom = ref<HTMLDivElement | null>(null)
const chartError = ref<string | null>(null)
const externalError = ref<string | null>(null)
let chart: ECharts | null = null

const zoomPeriod = ref<'1M' | '3M' | '6M' | '1Y' | 'ALL'>('ALL')
let resizeHandler: (() => void) | null = null

function safeNum(v: any, fallback: number = 0): number {
  const n = Number(v)
  return Number.isFinite(n) ? n : fallback
}

function addTradingDays(startDate: string, n: number): string[] {
  const dates: string[] = []
  const d = new Date(startDate + 'T00:00:00')
  let added = 0
  while (added < n) {
    d.setDate(d.getDate() + 1)
    if (d.getDay() !== 0 && d.getDay() !== 6) {
      added++
      const yyyy = d.getFullYear()
      const mm = String(d.getMonth() + 1).padStart(2, '0')
      const dd = String(d.getDate()).padStart(2, '0')
      dates.push(`${yyyy}-${mm}-${dd}`)
    }
  }
  return dates
}

function sparseLabels(dates: string[], maxLabels: number = 14): string[] {
  if (dates.length <= maxLabels) return [...dates]
  const step = Math.ceil(dates.length / maxLabels)
  return dates.map((d, i) => (i % step === 0 ? d : ''))
}

const allDates = computed<string[]>(() => {
  const histDates = props.historicalDates.length > 0
    ? props.historicalDates
    : props.historicalKlines.map((_, i) => {
        // 如果没有历史日期，使用实际日期（从今天往前推算）
        const d = new Date()
        d.setDate(d.getDate() - (props.historicalKlines.length - i))
        const yyyy = d.getFullYear()
        const mm = String(d.getMonth() + 1).padStart(2, '0')
        const dd = String(d.getDate()).padStart(2, '0')
        return `${yyyy}-${mm}-${dd}`
      })
  let predDates: string[]
  if (histDates.length > 0 && props.historicalDates.length > 0) {
    const lastDate = props.historicalDates[props.historicalDates.length - 1]
    predDates = addTradingDays(lastDate, props.predictions.length)
  } else {
    // 预测日期也从最后一天往后推算
    const lastDate = histDates.length > 0 ? histDates[histDates.length - 1] : histDates[histDates.length - 1]
    predDates = addTradingDays(lastDate, props.predictions.length)
  }
  return [...histDates, ...predDates]
})

function fmtNum(_row: any, _col: any, val: number) { return safeNum(val).toFixed(2) }

function fmtVol(_row: any, _col: any, val: number) {
  const v = safeNum(val)
  if (!v) return '-'
  if (v > 1e9) return (v / 1e9).toFixed(2) + 'B'
  if (v > 1e6) return (v / 1e6).toFixed(2) + 'M'
  return v.toFixed(0)
}

function runFix(val: any, decimals: number = 2): string { return safeNum(val).toFixed(decimals) }

function setZoom(period: '1M' | '3M' | '6M' | '1Y' | 'ALL') {
  zoomPeriod.value = period
  if (!chart) return
  const totalLen = allDates.value.length
  if (totalLen === 0 || period === 'ALL') { chart.dispatchAction({ type: 'dataZoom', start: 0, end: 100 }); return }
  const daysMap: Record<string, number> = { '1M': 22, '3M': 66, '6M': 132, '1Y': 252 }
  const bars = Math.min(daysMap[period], totalLen)
  chart.dispatchAction({ type: 'dataZoom', start: Math.max(0, 100 - (bars / totalLen) * 100), end: 100 })
}

function retryRender() { chartError.value = null; nextTick(renderChart) }

function renderChart() {
  if (!chartDom.value || props.predictions.length === 0) return
  const rect = chartDom.value.getBoundingClientRect()
  if (rect.width === 0 || rect.height === 0) { setTimeout(renderChart, 100); return }

  try { chart?.dispose() } catch {}
  chart = null
  try { chart = echarts.init(chartDom.value) } catch (e: any) { chartError.value = `ECharts 初始化失败: ${e?.message || e}`; return }

  const dates = allDates.value
  const displayDates = sparseLabels(dates)
  const splitIndex = props.historicalKlines.length
  const totalLen = dates.length
  const hasHistory = splitIndex > 0

  // 构建单根蜡烛图数组 [open, close, low, high]，全长度对齐 xAxis
  // 历史段用真实数据，预测段用真实数据，无数据位置用 null 占位
  const allCandle: (number[] | null)[] = []
  for (let i = 0; i < totalLen; i++) {
    if (i < splitIndex && i < props.historicalKlines.length) {
      const k = props.historicalKlines[i]
      allCandle.push([safeNum(k.open), safeNum(k.close), safeNum(k.low), safeNum(k.high)])
    } else if (i >= splitIndex) {
      const pi = i - splitIndex
      if (pi < props.predictions.length) {
        const p = props.predictions[pi]
        allCandle.push([safeNum(p.open), safeNum(p.close), safeNum(p.low), safeNum(p.high)])
      } else {
        allCandle.push(null)
      }
    } else {
      allCandle.push(null)
    }
  }

  // 预测收盘价趋势线（全长度）
  const predCloseLine: (number | null)[] = new Array(totalLen).fill(null)
  if (hasHistory) predCloseLine[splitIndex - 1] = safeNum(props.historicalKlines[splitIndex - 1]?.close)
  for (let i = 0; i < props.predictions.length; i++) predCloseLine[splitIndex + i] = safeNum(props.predictions[i].close)

  // 成交量（全长度）
  const allVolume: number[] = new Array(totalLen).fill(NaN)
  for (let i = 0; i < props.historicalKlines.length; i++) allVolume[i] = safeNum(props.historicalKlines[i].volume)
  for (let i = 0; i < props.predictions.length; i++) allVolume[splitIndex + i] = safeNum(props.predictions[i].volume)

  // dataZoom 范围
  let dzStart = 0
  let dzEnd = 100
  if (zoomPeriod.value !== 'ALL' && totalLen > 0) {
    const daysMap: Record<string, number> = { '1M': 22, '3M': 66, '6M': 132, '1Y': 252 }
    const bars = Math.min(daysMap[zoomPeriod.value], totalLen)
    dzStart = Math.max(0, ((totalLen - bars) / totalLen) * 100)
  }

  const series: any[] = []

  // ── 单根蜡烛图系列（历史 + 预测合并，null 占位） ──
  // null 在 candlestick 系列中会被跳过，不影响 Y 轴
  series.push({
    name: 'K线',
    type: 'candlestick',
    xAxisIndex: 0,
    yAxisIndex: 0,
    data: allCandle,
    barMaxWidth: 40,
    barMinWidth: 4,
    animation: false,
  })

  // 预测收盘价趋势线
  series.push({
    name: '预测趋势',
    type: 'line',
    data: predCloseLine,
    smooth: false,
    lineStyle: { color: '#e6a23c', width: 2 },
    itemStyle: { color: '#e6a23c' },
    symbol: 'circle', symbolSize: 5,
    z: 10,
  })

  // ── 单根成交量系列（历史 + 预测合并，NaN 占位） ──
  // 必须指定 xAxisIndex 和 yAxisIndex 映射到下方 grid
  series.push({
    name: '成交量',
    type: 'bar',
    xAxisIndex: 1,
    yAxisIndex: 1,
    data: allVolume,
    barWidth: '60%',
    itemStyle: {
      color: (params: any) => {
        const idx = params.dataIndex
        const v = allCandle[idx]
        if (!Array.isArray(v)) return 'transparent'
        const o = safeNum(v[0]), c = safeNum(v[1])
        // 根据涨跌着色，预测段半透明
        const alpha = idx >= splitIndex ? 0.25 : 0.4
        return c >= o ? `rgba(239,83,80,${alpha})` : `rgba(38,166,154,${alpha})`
      },
    },
  })

  // 历史/预测分隔线
  if (hasHistory) {
    series.push({
      name: '_divider',
      type: 'line',
      markLine: {
        silent: true, symbol: 'none',
        lineStyle: { color: '#909399', type: 'dashed', width: 1.5 },
        label: {
          show: true, position: 'start',
          formatter: '← 历史 | 预测 →',
          fontSize: 11, color: '#909399', backgroundColor: 'rgba(255,255,255,0.8)',
        },
        data: [{ xAxis: splitIndex - 1 }],
      },
      data: [],
    })
  }

  const legendNames = series.map((s: any) => s.name).filter((n: string) => n && !n.startsWith('_'))

  try {
    chart.setOption(
      {
        backgroundColor: '#ffffff', animation: true, animationDuration: 500,
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'cross', crossStyle: { color: '#999' }, label: { backgroundColor: '#333' } },
          backgroundColor: 'rgba(30,30,40,0.94)', borderColor: '#444', textStyle: { color: '#e0e0e0', fontSize: 12 },
          formatter: (params: any) => {
            if (!Array.isArray(params)) return ''
            const idx = params[0]?.dataIndex
            const date = dates[idx] || '?'
            const isPred = idx >= splitIndex
            const tag = isPred
              ? '<span style="color:#e6a23c;font-weight:600">[预测]</span>'
              : '<span style="color:#409eff;font-weight:600">[历史]</span>'
            const candle = allCandle[idx]
            let html = `<div style="font-weight:700;margin-bottom:6px;font-size:13px">${date} ${tag}</div>`
            if (Array.isArray(candle) && candle.length === 4) {
              const [o, c, l, h] = candle
              const change = c - o
              const changePct = o !== 0 ? ((change / o) * 100).toFixed(2) : '0.00'
              const clr = change >= 0 ? '#ef5350' : '#26a69a'
              html += `<div>开 ${runFix(o)} 收 ${runFix(c)} 高 ${runFix(h)} 低 ${runFix(l)}</div>`
              html += `<div>涨跌 <b style="color:${clr}">${change >= 0 ? '+' : ''}${runFix(change)} (${changePct}%)</b></div>`
            }
            const vol = allVolume[idx]
            if (Number.isFinite(vol) && vol > 0) {
              html += `<div style="margin-top:4px">成交量: <b>${fmtVol(null, null, vol)}</b></div>`
            }
            return html
          },
        },
        legend: { top: 6, left: 'center', data: legendNames, textStyle: { fontSize: 12 } },
        grid: [
          { left: '3%', right: '4%', top: 50, height: '50%' },
          { left: '3%', right: '4%', top: '75%', height: '15%' },
        ],
        xAxis: [
          {
            type: 'category', data: displayDates, gridIndex: 0, boundaryGap: true,
            axisLine: { lineStyle: { color: '#ccc' } },
            axisTick: { alignWithLabel: true, show: false },
            axisLabel: { fontSize: 10, color: '#888', rotate: dates.length > 60 ? 45 : 0 },
            splitLine: { show: false },
          },
          {
            type: 'category', data: displayDates, gridIndex: 1, boundaryGap: true,
            axisLine: { lineStyle: { color: '#ccc' } },
            axisTick: { show: false }, axisLabel: { show: false }, splitLine: { show: false },
          },
        ],
        yAxis: [
          {
            type: 'value', gridIndex: 0, scale: true, splitNumber: 5,
            axisLabel: {
              fontSize: 11, color: '#888',
              formatter: (v: number) => {
                const n = Number(v)
                if (!Number.isFinite(n) || n === 0) return ''
                return n >= 1000 ? n.toFixed(0) : n.toFixed(2)
              },
            },
            axisLine: { show: false }, axisTick: { show: false },
            splitLine: { lineStyle: { color: '#e8e8e8', type: 'dashed' } },
          },
          {
            type: 'value', gridIndex: 1,
            axisLabel: {
              fontSize: 10, color: '#888',
              formatter: (v: number) => {
                const n = Number(v)
                if (!Number.isFinite(n) || n === 0) return ''
                if (n >= 1e9) return (n / 1e9).toFixed(1) + 'B'
                if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M'
                if (n >= 1e3) return (n / 1e3).toFixed(0) + 'K'
                return n.toFixed(0)
              },
            },
            axisLine: { show: false }, axisTick: { show: false }, splitLine: { show: false }, splitNumber: 3,
          },
        ],
        dataZoom: [
          { type: 'inside', xAxisIndex: [0, 1], start: dzStart, end: dzEnd, zoomOnMouseWheel: true, moveOnMouseMove: true, moveOnMouseWheel: false },
          { type: 'slider', xAxisIndex: [0, 1], start: dzStart, end: dzEnd, height: 22, bottom: 6, borderColor: '#ddd', backgroundColor: '#f5f5f5', fillerColor: 'rgba(64,158,255,0.15)', handleStyle: { color: '#409eff', borderColor: '#409eff' }, textStyle: { fontSize: 10 } },
        ],
        series,
      },
      true
    )
    chartError.value = null
  } catch (e: any) {
    console.error('ECharts setOption error:', e)
    chartError.value = `图表渲染失败: ${e?.message || e}`
    try { chart?.dispose() } catch {}
    chart = null
  }

  if (zoomPeriod.value !== 'ALL') setTimeout(() => { try { setZoom(zoomPeriod.value) } catch {} }, 50)
}

watch(() => [props.predictions, props.historicalKlines, props.historicalDates] as const, () => {
  externalError.value = props.error || null
  zoomPeriod.value = 'ALL'
  nextTick(renderChart)
}, { deep: true })

watch(() => props.loading, (newLoading) => {
  if (newLoading) { try { chart?.dispose() } catch {}; chart = null; chartError.value = null }
})

onMounted(() => { resizeHandler = () => chart?.resize(); window.addEventListener('resize', resizeHandler); nextTick(renderChart) })

onBeforeUnmount(() => {
  if (resizeHandler) { window.removeEventListener('resize', resizeHandler); resizeHandler = null }
  try { chart?.dispose() } catch {}
  chart = null
})
</script>

<style lang="scss" scoped>
.prediction-chart-card { min-height: 400px; }
.card-header-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
.header-right { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.period-btns { flex-shrink: 0; }
.card-title { font-size: 15px; font-weight: 600; color: #303133; }
.inference-time { font-size: 12px; color: #909399; white-space: nowrap; }
.status-container { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 320px; color: #909399; }
.chart-container { width: 100%; height: 680px; }
.result-table { margin-top: 12px; }
.more-hint { text-align: center; font-size: 12px; color: #909399; margin-top: 8px; }
</style>
