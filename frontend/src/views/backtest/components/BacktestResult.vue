<template>
  <div class="backtest-result">
    <EmptyState
      v-if="!result"
      title="暂无回测结果"
      description="请在左侧配置参数后点击开始回测按钮"
    />

    <template v-else>
      <h3 class="result-title">回测结果</h3>

      <!-- 基础指标行 -->
      <el-row :gutter="12" class="metrics-row">
        <el-col :span="8">
          <DataCard
            title="累计收益"
            :formatted-value="formatPercent(result.metrics.total_return)"
            :value-color="getChangeColor(result.metrics.total_return)"
          />
        </el-col>
        <el-col :span="8">
          <DataCard
            title="年化收益"
            :formatted-value="formatPercent(result.metrics.annual_return)"
            :value-color="getChangeColor(result.metrics.annual_return)"
          />
        </el-col>
        <el-col :span="8">
          <DataCard
            title="夏普比率"
            :formatted-value="safeFormat(result.metrics.sharpe_ratio, '2f')"
            :value-color="getSharpeColor(result.metrics.sharpe_ratio)"
          />
        </el-col>
      </el-row>

      <el-row :gutter="12" class="metrics-row">
        <el-col :span="8">
          <DataCard
            title="最大回撤"
            :formatted-value="formatPercent(result.metrics.max_drawdown)"
            value-color="#f56c6c"
          />
        </el-col>
        <el-col :span="8">
          <DataCard
            title="胜率"
            :formatted-value="formatPercent(result.metrics.win_rate)"
          />
        </el-col>
        <el-col :span="8">
          <DataCard
            title="交易次数"
            :formatted-value="result.metrics.total_trades"
            unit="次"
          />
        </el-col>
      </el-row>

      <!-- 高阶指标行 -->
      <el-row :gutter="12" class="metrics-row">
        <el-col :span="6">
          <DataCard
            title="Alpha (α)"
            :formatted-value="safeFormat(result.metrics.alpha, '4f')"
            :value-color="getAlphaColor(result.metrics.alpha)"
            tooltip="策略相对基准的超额收益"
          />
        </el-col>
        <el-col :span="6">
          <DataCard
            title="Beta (β)"
            :formatted-value="safeFormat(result.metrics.beta, '2f')"
            tooltip="策略相对市场的敏感度"
          />
        </el-col>
        <el-col :span="6">
          <DataCard
            title="Calmar 比率"
            :formatted-value="safeFormat(result.metrics.calmar_ratio, '2f')"
            :value-color="getChangeColor(result.metrics.calmar_ratio)"
            tooltip="年化收益与最大回撤之比"
          />
        </el-col>
        <el-col :span="6">
          <DataCard
            title="最长回撤恢复"
            :formatted-value="result.metrics.max_drawdown_duration ?? 0"
            unit="天"
            tooltip="最大回撤从开始到恢复的最长天数"
          />
        </el-col>
      </el-row>

      <!-- 基准对比 -->
      <el-row :gutter="12" class="metrics-row" v-if="result.metrics.benchmark_return != null && result.metrics.benchmark_return !== 0">
        <el-col :span="12">
          <DataCard
            title="基准收益"
            :formatted-value="formatPercent(result.metrics.benchmark_return)"
            :value-color="getChangeColor(result.metrics.benchmark_return)"
            tooltip="基准指数（沪深300）同期收益"
          />
        </el-col>
        <el-col :span="12">
          <DataCard
            title="超额收益"
            :formatted-value="formatPercent(result.metrics.total_return - (result.metrics.benchmark_return || 0))"
            :value-color="getChangeColor(result.metrics.total_return - (result.metrics.benchmark_return || 0))"
            tooltip="策略收益相对基准的超额收益"
          />
        </el-col>
      </el-row>

      <!-- 主图表：K 线 + 净值曲线 + 买卖信号 -->
      <div class="chart-section">
        <h4 class="chart-title">K 线与净值曲线</h4>
        <v-chart
          class="chart-instance"
          :option="mainChartOption"
          :autoresize="true"
        />
      </div>

      <!-- 回撤图 -->
      <div class="chart-section">
        <h4 class="chart-title">回撤曲线</h4>
        <v-chart
          class="chart-instance chart-small"
          :option="drawdownChartOption"
          :autoresize="true"
        />
      </div>

      <!-- 交易明细 -->
      <div class="trades-table">
        <h4 class="chart-title">交易明细</h4>
        <el-table :data="result.trades" stripe size="small" max-height="300" style="width: 100%">
          <el-table-column prop="date" label="日期" width="110" />
          <el-table-column prop="type" label="类型" width="80">
            <template #default="{ row }">
              <el-tag :type="row.type === 'buy' ? 'danger' : 'success'" size="small">
                {{ row.type === 'buy' ? '买入' : '卖出' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="价格" width="100">
            <template #default="{ row }">{{ row.price.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="volume" label="数量" width="100">
            <template #default="{ row }">{{ Math.round(row.volume).toLocaleString() }} 股</template>
          </el-table-column>
          <el-table-column prop="cost" label="费用" width="90">
            <template #default="{ row }">
              <span v-if="row.cost != null" style="color: #e6a23c">
                {{ row.cost.toFixed(2) }}
              </span>
              <span v-else style="color: #c0c4cc">--</span>
            </template>
          </el-table-column>
          <el-table-column prop="profit" label="盈亏" min-width="120">
            <template #default="{ row }">
              <span
                v-if="row.profit !== undefined"
                :style="{ color: getChangeColor(row.profit) }"
              >
                {{ row.profit >= 0 ? '+' : '' }}{{ formatPercent(row.profit) }}
              </span>
              <span v-else style="color: #c0c4cc">--</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart, CandlestickChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  MarkPointComponent,
  VisualMapComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useBacktestStore } from '@/store/useBacktestStore'
import DataCard from '@/components/common/DataCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatPercent, getChangeColor } from '@/utils/formatters'

use([
  LineChart, CandlestickChart,
  TitleComponent, TooltipComponent, LegendComponent, GridComponent,
  MarkPointComponent, VisualMapComponent, CanvasRenderer,
])

const backtestStore = useBacktestStore()
const result = computed(() => backtestStore.result)

// ── 辅助函数 ──

function safeFormat(val: number | undefined | null, format: string): string {
  if (val == null || isNaN(val)) return '--'
  if (format === '2f') return val.toFixed(2)
  if (format === '4f') return val.toFixed(4)
  return String(val)
}

function getSharpeColor(val: number): string {
  if (val > 1) return '#67c23a'
  if (val > 0) return '#e6a23c'
  return '#f56c6c'
}

function getAlphaColor(val: number | undefined): string {
  if (val == null) return '#909399'
  if (val > 0) return '#67c23a'
  if (val < 0) return '#f56c6c'
  return '#909399'
}

// ── 主图表：K 线叠加净值 + 买卖信号 ──

const mainChartOption = computed(() => {
  const r = result.value
  if (!r?.equity_curve?.length) return {}

  // K 线数据
  const klineDates = r.kline_data?.map(d => d.date) || []
  const klineOhlc = r.kline_data?.map(d => [d.open, d.close, d.low, d.high]) || []

  // 净值曲线数据
  const eqDates = r.equity_curve.map(p => p.date)
  const eqValues = r.equity_curve.map(p => p.value)
  const initialCapital = eqValues[0] || 1_000_000
  // 净值归一化（相对初始资金的收益率）
  const eqReturns = eqValues.map(v => (v - initialCapital) / initialCapital)

  // 买卖信号标记（基于 trades）
  const buyMarkPoints = (r.trades || [])
    .filter(t => t.type === 'buy')
    .map(t => ({
      coord: [t.date, getKlineCloseForDate(r, t.date)],
      value: '买',
      itemStyle: { color: '#f56c6c' },
    }))

  const sellMarkPoints = (r.trades || [])
    .filter(t => t.type === 'sell')
    .map(t => ({
      coord: [t.date, getKlineCloseForDate(r, t.date)],
      value: '卖',
      itemStyle: { color: '#67c23a' },
    }))

  // 回撤阴影区域
  const drawdownDates = (r.drawdown_curve || []).map(d => d.date)
  const drawdownValues = (r.drawdown_curve || []).map(d => d.value)
  const ddAreaData: [number, number][] = drawdownValues.map((v, i) => [i, v])

  // X 轴日期取 K 线或净值曲线的并集
  const allDates = klineDates.length > 0 ? klineDates : eqDates

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
    },
    legend: {
      data: ['K 线', '净值曲线', '基准曲线'],
      top: 5,
      textStyle: { fontSize: 10 },
    },
    grid: [
      { left: '3%', right: '3%', top: 35, height: '45%' },  // K 线区域
      { left: '3%', right: '3%', top: '60%', height: '30%' }, // 净值区域
    ],
    xAxis: [
      {
        type: 'category',
        data: allDates,
        axisLabel: { fontSize: 9, show: true },
        gridIndex: 0,
        axisPointer: { link: [{ xAxisIndex: 1 }] },
      },
      {
        type: 'category',
        data: eqDates,
        axisLabel: { fontSize: 9, show: true },
        gridIndex: 1,
        axisPointer: { link: [{ xAxisIndex: 0 }] },
      },
    ],
    yAxis: [
      {
        type: 'value',
        scale: true,
        axisLabel: { fontSize: 9, formatter: '{value}' },
        gridIndex: 0,
        splitLine: { lineStyle: { color: '#f0f2f5' } },
      },
      {
        type: 'value',
        axisLabel: {
          fontSize: 9,
          formatter: (v: number) => (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%',
        },
        gridIndex: 1,
        splitLine: { lineStyle: { color: '#f0f2f5' } },
      },
    ],
    series: [
      // K 线
      {
        name: 'K 线',
        type: 'candlestick',
        data: klineOhlc,
        xAxisIndex: 0,
        yAxisIndex: 0,
        itemStyle: {
          color: '#f56c6c',        // 阳线
          color0: '#67c23a',       // 阴线
          borderColor: '#f56c6c',
          borderColor0: '#67c23a',
        },
        markPoint: {
          data: [
            ...buyMarkPoints.map(p => ({ ...p, symbol: 'pin', symbolSize: 24 })),
            ...sellMarkPoints.map(p => ({ ...p, symbol: 'pin', symbolSize: 24 })),
          ],
          label: { fontSize: 10, fontWeight: 700, color: '#fff' },
        },
      },
      // 净值曲线
      {
        name: '净值曲线',
        type: 'line',
        data: eqReturns,
        xAxisIndex: 1,
        yAxisIndex: 1,
        smooth: true,
        showSymbol: false,
        lineStyle: { color: '#409eff', width: 2 },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
              { offset: 1, color: 'rgba(64, 158, 255, 0.02)' },
            ],
          },
        },
        // 回撤阴影叠加
        markArea: {
          silent: true,
          itemStyle: { color: 'rgba(245, 108, 108, 0.15)' },
          data: ddAreaData.map(([_i, v]) => {
            if (v < -0.001) {
              return [[
                { yAxis: 0, itemStyle: { color: 'rgba(245, 108, 108, 0.12)' } },
                { yAxis: v },
              ]]
            }
            return null
          }).filter(Boolean),
        },
      },
    ],
  }
})

function getKlineCloseForDate(r: any, dateStr: string): number {
  const k = r.kline_data?.find((d: any) => d.date === dateStr)
  return k ? k.close : 0
}

// ── 回撤曲线 ──

const drawdownChartOption = computed(() => {
  const r = result.value
  if (!r?.drawdown_curve?.length) return {}

  const dates = r.drawdown_curve.map(p => p.date)
  const values = r.drawdown_curve.map(p => p.value)

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      formatter: (params: any[]) => {
        if (!params?.length) return ''
        const p = params[0]
        return `${p.axisValue}<br/>回撤: ${(p.value * 100).toFixed(2)}%`
      },
    },
    grid: { left: '3%', right: '3%', top: 10, bottom: 25 },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { fontSize: 9 },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        fontSize: 9,
        formatter: (v: number) => (v * 100).toFixed(1) + '%',
      },
    },
    series: [
      {
        name: '回撤',
        type: 'line',
        data: values,
        smooth: true,
        showSymbol: false,
        lineStyle: { color: '#f56c6c', width: 1.5 },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(245, 108, 108, 0.05)' },
              { offset: 1, color: 'rgba(245, 108, 108, 0.25)' },
            ],
          },
        },
      },
    ],
  }
})
</script>

<style lang="scss" scoped>
.backtest-result {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 20px;
  min-height: 400px;
}

.result-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
}

.metrics-row {
  margin-bottom: 12px;
}

.chart-section {
  margin-top: 16px;
}

.chart-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin: 0 0 8px 0;
}

.chart-instance {
  width: 100%;
  height: 320px;
}

.chart-instance.chart-small {
  height: 140px;
}

.trades-table {
  margin-top: 16px;
}
</style>
