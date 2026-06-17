<template>
  <div class="shareholder-count-panel">
    <div class="panel-header">
      <h3>股东户数变化</h3>
      <span class="date-tag" v-if="data.date">{{ data.date }}</span>
    </div>

    <el-table
      :data="data.stocks"
      stripe
      border
      style="width: 100%"
      :default-sort="{ prop: 'holder_change_rate', order: 'descending' }"
    >
      <el-table-column prop="code" label="代码" width="80" />
      <el-table-column prop="name" label="名称" width="100" />
      <el-table-column prop="end_date" label="截止日期" width="110" />
      <el-table-column prop="price" label="收盘价" width="80" align="right" />
      <el-table-column prop="change_pct" label="涨跌幅%" width="90" align="right">
        <template #default="{ row }">
          <span :class="row.change_pct >= 0 ? 'up' : 'down'">
            {{ row.change_pct >= 0 ? '+' : '' }}{{ row.change_pct.toFixed(2) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="holder_num" label="股东户数" width="110" align="right" sortable>
        <template #default="{ row }">
          {{ formatNumber(row.holder_num) }}
        </template>
      </el-table-column>
      <el-table-column prop="holder_change" label="户数变化" width="100" align="right">
        <template #default="{ row }">
          <span :class="row.holder_change >= 0 ? 'up' : 'down'">
            {{ row.holder_change >= 0 ? '+' : '' }}{{ formatNumber(row.holder_change) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="holder_change_rate" label="变化率%" width="100" align="right" sortable>
        <template #default="{ row }">
          <span :class="row.holder_change_rate >= 0 ? 'up' : 'down'">
            {{ row.holder_change_rate >= 0 ? '+' : '' }}{{ row.holder_change_rate.toFixed(2) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="avg_holding" label="人均持股" width="110" align="right">
        <template #default="{ row }">
          {{ formatNumber(row.avg_holding) }}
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
import { getShareholderCount, type ShareholderCountData } from '@/api/marketData'

const data = ref<ShareholderCountData>({
  date: '',
  total: 0,
  stocks: []
})

function formatNumber(num: number): string {
  if (num >= 100000000) {
    return (num / 100000000).toFixed(2) + '亿'
  }
  if (num >= 10000) {
    return (num / 10000).toFixed(2) + '万'
  }
  return num.toLocaleString()
}

onMounted(async () => {
  try {
    const res = await getShareholderCount()
    if (res.code === 0 && res.data) {
      data.value = res.data
    }
  } catch (e) {
    console.error('获取股东户数数据失败:', e)
  }
})
</script>

<style lang="scss" scoped>
.shareholder-count-panel {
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
