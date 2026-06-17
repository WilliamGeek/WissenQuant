<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">北向资金</span>
      <span class="panel-count">当日实时分钟流向</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="northboundData.data && northboundData.data.length > 0">
      <div class="northbound-summary">
        <el-row :gutter="16">
          <el-col :span="8">
            <div class="flow-card" :class="latestTotal >= 0 ? 'inflow' : 'outflow'">
              <div class="flow-label">北向资金净流入</div>
              <div class="flow-value">{{ formatYi(latestTotal) }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="flow-card" :class="latestHgt >= 0 ? 'inflow' : 'outflow'">
              <div class="flow-label">沪股通</div>
              <div class="flow-value">{{ formatYi(latestHgt) }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="flow-card" :class="latestSgt >= 0 ? 'inflow' : 'outflow'">
              <div class="flow-label">深股通</div>
              <div class="flow-value">{{ formatYi(latestSgt) }}</div>
            </div>
          </el-col>
        </el-row>
      </div>
      <div class="chart-container">
        <div ref="chartRef" style="width: 100%; height: 400px;"></div>
      </div>
    </template>
    <el-empty v-else description="暂无北向资金数据" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { getNorthbound } from '@/api/marketData'
import type { NorthboundData } from '@/api/marketData'
import * as echarts from 'echarts'

const loading = ref(false)
const northboundData = ref<NorthboundData>({ data: [], total_points: 0 })
const chartRef = ref<HTMLElement | null>(null)
let chartInstance: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null

const latestTotal = computed(() => {
  const data = northboundData.value.data
  if (!data || data.length === 0) return 0
  return data[data.length - 1].total_yi || 0
})

const latestHgt = computed(() => {
  const data = northboundData.value.data
  if (!data || data.length === 0) return 0
  return data[data.length - 1].hgt_yi || 0
})

const latestSgt = computed(() => {
  const data = northboundData.value.data
  if (!data || data.length === 0) return 0
  return data[data.length - 1].sgt_yi || 0
})

function formatYi(val: number): string {
  if (val === 0) return '0.00亿'
  const abs = Math.abs(val)
  const sign = val > 0 ? '+' : '-'
  return `${sign}${abs.toFixed(2)}亿`
}

function initChart() {
  if (!chartRef.value) return
  
  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
    // 用 ResizeObserver 监听容器尺寸变化，解决 Tab 切换时宽度为0的问题
    resizeObserver = new ResizeObserver(() => {
      chartInstance?.resize()
    })
    resizeObserver.observe(chartRef.value)
  }
  
  const data = northboundData.value.data
  const times = data.map(d => d.time)
  const hgtData = data.map(d => d.hgt_yi)
  const sgtData = data.map(d => d.sgt_yi)
  const totalData = data.map(d => d.total_yi)
  
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (params: any) => {
        const time = params[0].axisValue
        let html = `<div style="font-weight:600;margin-bottom:4px">${time}</div>`
        params.forEach((p: any) => {
          const val = p.value
          const color = val >= 0 ? '#f56c6c' : '#67c23a'
          html += `<div style="display:flex;justify-content:space-between;gap:12px">
            <span>${p.marker}${p.seriesName}</span>
            <span style="color:${color};font-weight:600">${val?.toFixed(2) || '0.00'}亿</span>
          </div>`
        })
        return html
      }
    },
    legend: {
      data: ['沪股通', '深股通', '北向合计'],
      top: 10,
      textStyle: { fontSize: 12 }
    },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: {
      type: 'category',
      data: times,
      axisLine: { lineStyle: { color: '#dcdfe6' } },
      axisLabel: { color: '#606266', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      name: '亿元',
      axisLine: { lineStyle: { color: '#dcdfe6' } },
      axisLabel: { color: '#606266', fontSize: 11 },
      splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }
    },
    series: [
      {
        name: '沪股通',
        type: 'line',
        data: hgtData,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 2 },
        itemStyle: { color: '#409eff' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64,158,255,0.3)' },
            { offset: 1, color: 'rgba(64,158,255,0.05)' }
          ])
        }
      },
      {
        name: '深股通',
        type: 'line',
        data: sgtData,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 2 },
        itemStyle: { color: '#67c23a' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103,194,58,0.3)' },
            { offset: 1, color: 'rgba(103,194,58,0.05)' }
          ])
        }
      },
      {
        name: '北向合计',
        type: 'line',
        data: totalData,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3 },
        itemStyle: { color: '#f56c6c' }
      }
    ]
  }
  
  chartInstance.setOption(option)
}

async function loadData() {
  loading.value = true
  try {
    const res = await getNorthbound()
    northboundData.value = res.data
    setTimeout(() => initChart(), 100)
  } catch (e) {
    console.error('加载北向资金数据失败:', e)
    northboundData.value = { data: [], total_points: 0 }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  resizeObserver?.disconnect()
  chartInstance?.dispose()
})

function handleResize() {
  chartInstance?.resize()
}
</script>

<style lang="scss" scoped>
.panel { }
.panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.panel-title { font-size: 14px; font-weight: 600; color: #303133; }
.panel-count { font-size: 12px; color: #909399; }
.loading { text-align: center; padding: 20px; color: #909399; }

.northbound-summary {
  margin-bottom: 20px;
}

.flow-card {
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  text-align: center;
  border: 1px solid #e4e7ed;
  transition: all 0.2s;

  &:hover {
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }

  &.inflow {
    border-left: 3px solid #f56c6c;
  }

  &.outflow {
    border-left: 3px solid #67c23a;
  }
}

.flow-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.flow-value {
  font-size: 20px;
  font-weight: 700;

  .inflow & {
    color: #f56c6c;
  }

  .outflow & {
    color: #67c23a;
  }
}

.chart-container {
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  border: 1px solid #e4e7ed;
}
</style>
