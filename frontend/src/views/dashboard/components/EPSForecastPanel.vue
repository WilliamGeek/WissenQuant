<template>
  <div class="eps-forecast-panel">
    <div class="panel-header">
      <h3>一致预期EPS</h3>
      <span class="stock-code" v-if="stockCode">{{ stockCode }}</span>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="forecasts.length === 0" class="empty">暂无预期数据</div>
    <div v-else class="forecast-content">
      <el-table :data="forecasts" size="small" stripe border>
        <el-table-column prop="year" label="年度" width="100" />
        <el-table-column label="分析师数量" width="100" align="right">
          <template #default="{ row }">
            {{ row.analyst_count }}
          </template>
        </el-table-column>
        <el-table-column label="EPS最小值" width="100" align="right">
          <template #default="{ row }">
            {{ row.eps_min.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="EPS均值" width="100" align="right">
          <template #default="{ row }">
            <span class="eps-avg">{{ row.eps_avg.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="EPS最大值" width="100" align="right">
          <template #default="{ row }">
            {{ row.eps_max.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="预期区间" min-width="150">
          <template #default="{ row }">
            <div class="eps-range">
              <div class="range-bar">
                <div 
                  class="range-fill" 
                  :style="{ 
                    left: getRangePosition(row.eps_min, row.eps_min, row.eps_max) + '%',
                    width: getRangeWidth(row.eps_avg, row.eps_min, row.eps_max) + '%'
                  }"
                ></div>
              </div>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { getEPSForecast, type EPSForecastItem } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const forecasts = ref<EPSForecastItem[]>([])
const loading = ref(false)

const getRangePosition = (value: number, min: number, max: number) => {
  if (max === min) return 0
  return ((value - min) / (max - min)) * 100
}

const getRangeWidth = (avg: number, min: number, max: number) => {
  if (max === min) return 100
  return ((avg - min) / (max - min)) * 100
}

const loadData = async () => {
  if (!props.stockCode) return
  loading.value = true
  try {
    const res = await getEPSForecast(props.stockCode)
    forecasts.value = res.data || []
  } catch (e) {
    console.error('获取一致预期EPS失败:', e)
    forecasts.value = []
  } finally {
    loading.value = false
  }
}

watch(() => props.stockCode, loadData)

onMounted(loadData)
</script>

<style scoped lang="scss">
.eps-forecast-panel {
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

  .eps-avg {
    font-weight: bold;
    color: #409eff;
  }

  .eps-range {
    .range-bar {
      height: 6px;
      background: #e4e7ed;
      border-radius: 3px;
      position: relative;
      overflow: hidden;

      .range-fill {
        position: absolute;
        height: 100%;
        background: linear-gradient(90deg, #67c23a, #409eff);
        border-radius: 3px;
      }
    }
  }
}
</style>
