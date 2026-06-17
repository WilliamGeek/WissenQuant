<template>
  <div class="trade-list">
    <h4 class="section-title">交易明细</h4>
    <el-table :data="trades" size="small" max-height="300" empty-text="暂无交易记录">
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="type" label="类型" width="70">
        <template #default="{ row }">
          <el-tag :type="row.type === 'buy' ? 'danger' : 'success'" size="small">{{ row.type === 'buy' ? '买入' : '卖出' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="price" label="价格" width="90">
        <template #default="{ row }">{{ row.price?.toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="volume" label="数量" width="80">
        <template #default="{ row }">{{ row.volume?.toFixed(0) }}</template>
      </el-table-column>
      <el-table-column prop="profit" label="盈亏" width="90">
        <template #default="{ row }">
          <span v-if="row.profit != null" :style="{ color: row.profit >= 0 ? '#f56c6c' : '#67c23a' }">
            {{ (row.profit >= 0 ? '+' : '') + row.profit?.toFixed(2) }}
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import type { TradeRecord } from '@/types/backtest'

defineProps<{ trades: TradeRecord[] }>()
</script>

<style lang="scss" scoped>
.trade-list { margin-top: 16px; }
.section-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 12px 0; }
</style>