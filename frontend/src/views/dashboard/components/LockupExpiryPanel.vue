<template>
  <div class="lockup-expiry-panel">
    <div class="panel-header">
      <h3>限售解禁日历</h3>
      <span class="stock-code" v-if="stockCode">{{ stockCode }}</span>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="isEmpty" class="empty">暂无解禁数据</div>
    <div v-else class="expiry-container">
      <!-- 近期解禁 -->
      <div class="expiry-section" v-if="data.upcoming && data.upcoming.length > 0">
        <h4>近期解禁</h4>
        <el-table :data="data.upcoming" size="small" stripe border>
          <el-table-column prop="date" label="解禁日期" width="120" />
          <el-table-column prop="type" label="股份类型" min-width="150" />
          <el-table-column label="解禁数量(万股)" width="140" align="right">
            <template #default="{ row }">
              {{ formatNumber(row.shares) }}
            </template>
          </el-table-column>
          <el-table-column label="占总股本(%)" width="120" align="right">
            <template #default="{ row }">
              <span :class="getRatioClass(row.ratio)">
                {{ row.ratio.toFixed(2) }}%
              </span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 历史解禁 -->
      <div class="expiry-section" v-if="data.history && data.history.length > 0">
        <h4>历史解禁</h4>
        <el-table :data="data.history" size="small" stripe border>
          <el-table-column prop="date" label="解禁日期" width="120" />
          <el-table-column prop="type" label="股份类型" min-width="150" />
          <el-table-column label="解禁数量(万股)" width="140" align="right">
            <template #default="{ row }">
              {{ formatNumber(row.shares) }}
            </template>
          </el-table-column>
          <el-table-column label="占总股本(%)" width="120" align="right">
            <template #default="{ row }">
              {{ row.ratio.toFixed(2) }}%
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { getLockupExpiry, type LockupExpiryData } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const data = ref<LockupExpiryData>({
  code: '',
  history: [],
  upcoming: []
})
const loading = ref(false)

const isEmpty = computed(() => {
  return (!data.value.upcoming || data.value.upcoming.length === 0) &&
         (!data.value.history || data.value.history.length === 0)
})

const formatNumber = (num: number) => {
  return (num / 10000).toFixed(2)
}

const getRatioClass = (ratio: number) => {
  if (ratio >= 10) return 'ratio-high'
  if (ratio >= 5) return 'ratio-medium'
  return 'ratio-low'
}

const loadData = async () => {
  if (!props.stockCode) return
  loading.value = true
  try {
    const res = await getLockupExpiry(props.stockCode)
    data.value = res.data || { code: '', history: [], upcoming: [] }
  } catch (e) {
    console.error('获取限售解禁数据失败:', e)
    data.value = { code: '', history: [], upcoming: [] }
  } finally {
    loading.value = false
  }
}

watch(() => props.stockCode, loadData)

onMounted(loadData)
</script>

<style scoped lang="scss">
.lockup-expiry-panel {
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

  .expiry-container {
    .expiry-section {
      margin-bottom: 24px;

      h4 {
        margin: 0 0 12px 0;
        font-size: 14px;
        color: #606266;
        font-weight: 600;
      }

      .ratio-high {
        color: #f56c6c;
        font-weight: bold;
      }

      .ratio-medium {
        color: #e6a23c;
        font-weight: bold;
      }

      .ratio-low {
        color: #67c23a;
      }
    }
  }
}
</style>
