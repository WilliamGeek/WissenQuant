<template>
  <div class="volume-chart">
    <v-chart class="volume-canvas" :option="option" :autoresize="true" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { TooltipComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { KlineData } from '@/types/stock'

use([BarChart, TooltipComponent, GridComponent, CanvasRenderer])

const props = defineProps<{ data: KlineData[] }>()

const option = computed(() => ({
  tooltip: { trigger: 'axis' },
  grid: { left: '3%', right: '3%', top: 5, bottom: '5%', containLabel: true },
  xAxis: { type: 'category', data: props.data.map(d => d.date), axisLabel: { show: false } },
  yAxis: { axisLabel: { fontSize: 10, formatter: (v: number) => (v / 1e6).toFixed(0) + 'M' } },
  series: [{
    name: '成交量',
    type: 'bar',
    data: props.data.map((d, i) => ({
      value: d.volume,
      itemStyle: { color: d.close >= d.open ? '#ef5350' : '#26a69a' },
    })),
  }],
}))
</script>

<style lang="scss" scoped>
.volume-chart { width: 100%; }
.volume-canvas { width: 100%; height: 120px; }
</style>