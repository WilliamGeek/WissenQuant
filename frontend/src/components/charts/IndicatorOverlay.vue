<template>
  <div class="indicator-overlay">
    <LoadingSpinner v-if="loading" :size="20" text="加载指标..." />
    <EmptyState v-else-if="!data" title="暂无指标数据" />
    <v-chart v-else class="indicator-chart" :option="option" :autoresize="true" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { TooltipComponent, GridComponent, MarkLineComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'

use([LineChart, BarChart, TooltipComponent, GridComponent, MarkLineComponent, CanvasRenderer])

const props = withDefaults(defineProps<{
  indicator: string
  data: any
  loading?: boolean
}>(), { loading: false })

const option = computed(() => {
  if (!props.data || !props.data.values) return {}
  const { dates, values, name } = props.data

  if (name === 'MACD') {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '3%', bottom: '5%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { fontSize: 10 } },
      yAxis: { scale: true, axisLabel: { fontSize: 10 } },
      series: [
        { name: 'DIF', type: 'line', data: values.DIF, symbol: 'none', lineStyle: { color: '#2196f3', width: 1 } },
        { name: 'DEA', type: 'line', data: values.DEA, symbol: 'none', lineStyle: { color: '#ff9800', width: 1 } },
        { name: 'MACD', type: 'bar', data: values.MACD, itemStyle: { color: (p: any) => (p.value ?? 0) >= 0 ? '#ef5350' : '#26a69a' } },
      ],
    }
  }

  if (name === 'RSI') {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '3%', bottom: '5%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { fontSize: 10 } },
      yAxis: { min: 0, max: 100, axisLabel: { fontSize: 10 } },
      series: [
        { name: 'RSI', type: 'line', data: values, symbol: 'none', lineStyle: { color: '#7c4dff', width: 1.5 }, markLine: { silent: true, data: [{ yAxis: 70, lineStyle: { color: '#ef5350', type: 'dashed' } }, { yAxis: 30, lineStyle: { color: '#26a69a', type: 'dashed' } }] } },
      ],
    }
  }

  if (name === 'KDJ') {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '3%', bottom: '5%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { fontSize: 10 } },
      yAxis: { min: 0, max: 100, axisLabel: { fontSize: 10 } },
      series: [
        { name: 'K', type: 'line', data: values.K, symbol: 'none', lineStyle: { color: '#ff9800', width: 1 } },
        { name: 'D', type: 'line', data: values.D, symbol: 'none', lineStyle: { color: '#2196f3', width: 1 } },
        { name: 'J', type: 'line', data: values.J, symbol: 'none', lineStyle: { color: '#e91e63', width: 1 } },
      ],
    }
  }

  return {}
})
</script>

<style lang="scss" scoped>
.indicator-overlay { min-height: 150px; }
.indicator-chart { width: 100%; height: 200px; }
</style>