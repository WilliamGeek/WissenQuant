<template>
  <div class="performance-metrics">
    <h4 class="section-title">绩效指标</h4>
    <el-row :gutter="12">
      <el-col :span="8">
        <DataCard title="累计收益" :formatted-value="formatPercent(metrics.total_return)" :value-color="getChangeColor(metrics.total_return)" />
      </el-col>
      <el-col :span="8">
        <DataCard title="年化收益" :formatted-value="formatPercent(metrics.annual_return)" :value-color="getChangeColor(metrics.annual_return)" />
      </el-col>
      <el-col :span="8">
        <DataCard title="夏普比率" :formatted-value="metrics.sharpe_ratio?.toFixed(2)" />
      </el-col>
      <el-col :span="8">
        <DataCard title="最大回撤" :formatted-value="formatPercent(metrics.max_drawdown)" value-color="#f56c6c" />
      </el-col>
      <el-col :span="8">
        <DataCard title="胜率" :formatted-value="formatPercent(metrics.win_rate)" />
      </el-col>
      <el-col :span="8">
        <DataCard title="交易次数" :formatted-value="metrics.total_trades" unit="次" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import type { PerformanceMetrics } from '@/types/backtest'
import DataCard from '@/components/common/DataCard.vue'
import { formatPercent, getChangeColor } from '@/utils/formatters'

defineProps<{ metrics: PerformanceMetrics }>()
</script>

<style lang="scss" scoped>
.performance-metrics { margin-bottom: 16px; }
.section-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 12px 0; }
</style>