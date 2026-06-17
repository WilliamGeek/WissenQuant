<template>
  <div class="equity-curve">
    <v-chart class="equity-canvas" :option="option" :autoresize="true" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent, CanvasRenderer])

const props = defineProps<{
  equityData: Array<{ date: string; value: number }>
  drawdownData?: Array<{ date: string; value: number }>
}>()

const option = computed(() => ({
  title: { text: '净值曲线', left: 'center', textStyle: { fontSize: 14 } },
  tooltip: { trigger: 'axis' },
  legend: { bottom: 0, data: ['净值', '回撤'] },
  grid: { left: '3%', right: '4%', top: 40, bottom: 30, containLabel: true },
  xAxis: { type: 'category', data: props.equityData.map(d => d.date), axisLabel: { fontSize: 10 } },
  yAxis: [
    { type: 'value', name: '净值', axisLabel: { fontSize: 10 } },
    ...(props.drawdownData?.length ? [{ type: 'value', name: '回撤(%)', axisLabel: { fontSize: 10, formatter: '{value}%' } }] : []),
  ],
  series: [
    { name: '净值', type: 'line', data: props.equityData.map(d => d.value), smooth: true, symbol: 'none', lineStyle: { color: '#409eff', width: 2 }, areaStyle: { color: 'rgba(64,158,255,0.1)' } },
    ...(props.drawdownData?.length ? [{ name: '回撤', type: 'line', yAxisIndex: 1, data: props.drawdownData.map(d => d.value), smooth: true, symbol: 'none', lineStyle: { color: '#f56c6c', width: 1, type: 'dashed' as const }, areaStyle: { color: 'rgba(245,108,108,0.05)' } }] : []),
  ],
}))
</script>

<style lang="scss" scoped>
.equity-curve { width: 100%; }
.equity-canvas { width: 100%; height: 350px; }
</style>