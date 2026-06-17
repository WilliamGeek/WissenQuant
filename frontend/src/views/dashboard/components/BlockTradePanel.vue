<template>
  <div class="block-trade-panel">
    <div class="panel-header">
      <h3>大宗交易数据</h3>
      <span class="date-tag" v-if="data.date">{{ data.date }}</span>
    </div>

    <el-table
      :data="data.stocks"
      stripe
      border
      style="width: 100%"
      :default-sort="{ prop: 'deal_amount', order: 'descending' }"
    >
      <el-table-column prop="code" label="代码" width="80" />
      <el-table-column prop="name" label="名称" width="100" />
      <el-table-column prop="close" label="收盘价" width="80" align="right" />
      <el-table-column prop="change_pct" label="涨跌幅%" width="90" align="right">
        <template #default="{ row }">
          <span :class="row.change_pct >= 0 ? 'up' : 'down'">
            {{ row.change_pct >= 0 ? '+' : '' }}{{ row.change_pct.toFixed(2) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="deal_price" label="成交价" width="90" align="right" />
      <el-table-column prop="deal_volume" label="成交量(股)" width="110" align="right" />
      <el-table-column prop="deal_amount" label="成交金额(亿)" width="120" align="right" sortable>
        <template #default="{ row }">
          {{ row.deal_amount.toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column prop="premium_rate" label="溢价率%" width="100" align="right" sortable>
        <template #default="{ row }">
          <span :class="row.premium_rate >= 0 ? 'up' : 'down'">
            {{ row.premium_rate >= 0 ? '+' : '' }}{{ row.premium_rate.toFixed(2) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="buyer" label="买方营业部" min-width="180" show-overflow-tooltip />
      <el-table-column prop="seller" label="卖方营业部" min-width="180" show-overflow-tooltip />
    </el-table>

    <div class="panel-footer" v-if="data.total > 0">
      共 {{ data.total }} 条记录
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getBlockTrade, type BlockTradeData } from '@/api/marketData'

const data = ref<BlockTradeData>({
  date: '',
  total: 0,
  stocks: []
})

onMounted(async () => {
  try {
    const res = await getBlockTrade()
    if (res.code === 0 && res.data) {
      data.value = res.data
    }
  } catch (e) {
    console.error('获取大宗交易数据失败:', e)
  }
})
</script>

<style lang="scss" scoped>
.block-trade-panel {
  .panel-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 12px;

    h3 {
      margin: 0;
      font-size: 16px;
    }

    .date-tag {
      font-size: 12px;
      color: #909399;
      background: #f4f4f5;
      padding: 2px 8px;
      border-radius: 4px;
    }
  }

  .up {
    color: #f56c6c;
  }

  .down {
    color: #67c23a;
  }

  .panel-footer {
    margin-top: 12px;
    text-align: right;
    font-size: 12px;
    color: #909399;
  }
}
</style>
