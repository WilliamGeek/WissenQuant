<template>
  <div class="operation-table">
    <div class="table-header">
      <h4 class="section-title">操作明细</h4>
      <el-button
        v-if="trades.length > 0"
        type="primary"
        size="small"
        @click="exportCSV"
      >
        导出 CSV
      </el-button>
    </div>
    <el-table
      :data="trades"
      stripe
      size="small"
      max-height="400"
      empty-text="暂无操作记录"
      style="width: 100%"
    >
      <el-table-column prop="trans_date" label="交易时间" width="150" />
      <el-table-column prop="stock_code" label="股票代码" width="90" />
      <el-table-column prop="stock_name" label="股票名称" width="90" />
      <el-table-column label="操作" width="70">
        <template #default="{ row }">
          <el-tag
            :type="row.buy_sell === 1 ? 'danger' : 'success'"
            size="small"
          >
            {{ row.buy_sell === 1 ? '买入' : '卖出' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="开/平" width="60">
        <template #default="{ row }">
          <el-tag
            :type="row.op === 1 ? 'warning' : 'info'"
            size="small"
          >
            {{ row.op === 1 ? '开仓' : '平仓' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="成交价格" width="90">
        <template #default="{ row }">
          {{ row.trans_price?.toFixed(2) ?? row.price?.toFixed(2) ?? '--' }}
        </template>
      </el-table-column>
      <el-table-column label="成交数量" width="90">
        <template #default="{ row }">
          {{ (row.trans_count ?? row.volume)?.toLocaleString() }} 股
        </template>
      </el-table-column>
      <el-table-column label="成交金额" width="110">
        <template #default="{ row }">
          {{ row.trans_amount != null ? row.trans_amount.toFixed(2) : '--' }}
        </template>
      </el-table-column>
      <el-table-column label="市场" width="60">
        <template #default="{ row }">
          {{ row.market === 2 ? '沪' : '深' }}
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import type { TradeRecord } from '@/types/backtest'

const props = defineProps<{ trades: TradeRecord[] }>()

function exportCSV() {
  const headers = [
    'stock_name', 'trans_amount', 'trans_count', 'trans_price',
    'stock_code', 'trans_date', 'buy_sell', 'market', 'op',
  ]
  const rows = props.trades.map(t => [
    t.stock_name ?? '',
    t.trans_amount ?? 0,
    t.trans_count ?? 0,
    t.trans_price ?? t.price ?? 0,
    t.stock_code ?? '',
    t.trans_date ?? t.date ?? '',
    t.buy_sell ?? (t.type === 'buy' ? 1 : 2),
    t.market ?? 1,
    t.op ?? (t.type === 'buy' ? 1 : 2),
  ])

  const csvContent = [
    headers.join(','),
    ...rows.map(r => r.join(',')),
  ].join('\n')

  const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `操作明细_${new Date().toISOString().slice(0, 10)}.csv`
  link.click()
  URL.revokeObjectURL(url)
}
</script>

<style lang="scss" scoped>
.operation-table {
  margin-top: 16px;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}
</style>
