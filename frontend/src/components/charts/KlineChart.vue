<template>
  <div class="kline-chart-wrapper" :style="{ height }">
    <LoadingSpinner v-if="loading" text="加载K线数据..." />
    <EmptyState v-else-if="!data.length" title="暂无K线数据" />
    <v-chart v-else class="kline-canvas" :option="option" :autoresize="true" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { KlineData } from '@/types/stock'
import { calcMA, toCandlestickFormat } from '@/utils/chartHelpers'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'

use([CandlestickChart, LineChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent, CanvasRenderer])

const props = withDefaults(defineProps<{
  data: KlineData[]
  height?: string
  loading?: boolean
}>(), {
  height: '500px',
  loading: false,
})

const option = computed(() => {
  if (!props.data.length) return {}
  const dates = props.data.map(d => d.date)
  const candlestick = toCandlestickFormat(props.data)
  const volumes = props.data.map(d => d.volume)

  const maColors = ['#fdd835', '#42a5f5', '#ab47bc', '#66bb6a']
  const maSeries = [5, 10, 20, 60].map((period, i) => ({
    name: `MA${period}`,
    type: 'line',
    data: calcMA(props.data, period),
    smooth: true,
    lineStyle: { width: 1, color: maColors[i] },
    itemStyle: { color: maColors[i] },
    symbol: 'none',
  }))

  return {
    backgroundColor: '#fff',
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { top: 0, left: 'center', data: ['K线', 'MA5', 'MA10', 'MA20', 'MA60', '成交量'] },
    grid: [
      { left: '3%', right: '3%', top: 40, height: '60%' },
      { left: '3%', right: '3%', top: '75%', height: '16%' },
    ],
    xAxis: [
      { type: 'category', data: dates, gridIndex: 0, axisLabel: { fontSize: 11 } },
      { type: 'category', data: dates, gridIndex: 1, axisLabel: { show: false } },
    ],
    yAxis: [
      { scale: true, gridIndex: 0, axisLabel: { fontSize: 11 } },
      { gridIndex: 1, axisLabel: { fontSize: 11 } },
    ],
    dataZoom: [{ type: 'slider', xAxisIndex: [0, 1], start: 70, end: 100, height: 20, bottom: 0 }],
    series: [
      { name: 'K线', type: 'candlestick', data: candlestick, itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' } },
      ...maSeries,
      { name: '成交量', type: 'bar', yAxisIndex: 1, data: volumes, itemStyle: { color: (p: any) => props.data[p.dataIndex]?.close >= props.data[p.dataIndex]?.open ? '#ef5350' : '#26a69a' } },
    ],
  }
})
</script>

<style lang="scss" scoped>
.kline-chart-wrapper { min-height: 300px; }
.kline-canvas { width: 100%; height: 100%; }
</style>