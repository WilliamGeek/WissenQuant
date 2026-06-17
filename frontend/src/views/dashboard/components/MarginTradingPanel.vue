<template>
  <div class="margin-trading-panel">
    <div class="panel-header">
      <h3>融资融券数据</h3>
      <span class="date-tag" v-if="data.date">{{ data.date }}</span>
    </div>

    <el-table
      :data="data.stocks"
      stripe
      border
      style="width: 100%"
      :default-sort="{ prop: 'rz_ye', order: 'descending' }"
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
      <el-table-column prop="rz_ye" label="融资余额(亿)" width="120" align="right" sortable>
        <template #default="{ row }">
          {{ row.rz_ye.toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column prop="rz_buy" label="融资买入(亿)" width="120" align="right">
        <template #default="{ row }">
          {{ row.rz_buy.toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column prop="rz_repay" label="融资偿还(亿)" width="120" align="right">
        <template #default="{ row }">
          {{ row.rz_repay.toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column prop="rq_ye" label="融券余额(亿)" width="120" align="right">
        <template #default="{ row }">
          {{ row.rq_ye.toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column prop="rzrq_ye" label="两融余额(亿)" width="120" align="right" sortable>
        <template #default="{ row }">
          {{ row.rzrq_ye.toFixed(2) }}
        </template>
      </el-table-column>
    </el-table>

    <div class="panel-footer" v-if="data.total > 0">
      共 {{ data.total }} 条记录
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getMarginTrading, type MarginTradingData } from '@/api/marketData'

const data = ref<MarginTradingData>({
  date: '',
  total: 0,
  stocks: []
})

onMounted(async () => {
  try {
    const res = await getMarginTrading()
    if (res.code === 0 && res.data) {
      data.value = res.data
    }
  } catch (e) {
    console.error('获取融资融券数据失败:', e)
  }
})
</script>

<style lang="scss" scoped>
.margin-trading-panel {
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
