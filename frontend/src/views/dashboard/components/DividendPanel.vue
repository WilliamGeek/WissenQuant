<template>
  <div class="dividend-panel">
    <div class="panel-header">
      <h3>分红送转历史</h3>
      <span class="stock-code" v-if="stockCode">{{ stockCode }}</span>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="dividends.length === 0" class="empty">暂无分红数据</div>
    <div v-else class="dividend-table">
      <el-table :data="dividends" size="small" stripe border>
        <el-table-column prop="date" label="除权日" width="120" />
        <el-table-column label="每股分红(元)" width="120" align="right">
          <template #default="{ row }">
            <span v-if="row.bonus_rmb > 0">{{ row.bonus_rmb.toFixed(2) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="送股比例" width="100" align="right">
          <template #default="{ row }">
            <span v-if="row.bonus_ratio > 0">10送{{ row.bonus_ratio }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="转增比例" width="100" align="right">
          <template #default="{ row }">
            <span v-if="row.transfer_ratio > 0">10转{{ row.transfer_ratio }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="plan" label="分配方案" min-width="200" show-overflow-tooltip />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { getDividendHistory, type DividendItem } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const dividends = ref<DividendItem[]>([])
const loading = ref(false)

const loadData = async () => {
  if (!props.stockCode) return
  loading.value = true
  try {
    const res = await getDividendHistory(props.stockCode)
    dividends.value = res.data || []
  } catch (e) {
    console.error('获取分红数据失败:', e)
    dividends.value = []
  } finally {
    loading.value = false
  }
}

watch(() => props.stockCode, loadData)

onMounted(loadData)
</script>

<style scoped lang="scss">
.dividend-panel {
  padding: 16px;

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;

    h3 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .stock-code {
      font-size: 12px;
      color: #909399;
    }
  }

  .loading,
  .empty {
    text-align: center;
    padding: 40px;
    color: #909399;
  }

  .text-muted {
    color: #c0c4cc;
  }
}
</style>
