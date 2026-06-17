<template>
  <div class="recent-strategies">
    <div class="section-header">
      <h3 class="section-title">最近策略</h3>
      <el-button text type="primary" @click="$router.push('/strategy-generator')">
        查看全部
      </el-button>
    </div>

    <LoadingSpinner v-if="loading" text="加载策略列表中..." />

    <EmptyState
      v-else-if="!loading && strategies.length === 0"
      title="暂无策略"
      description="点击上方 AI策略生成 创建你的第一个策略"
    >
      <template #action>
        <el-button type="primary" @click="$router.push('/strategy-generator')">
          去创建
        </el-button>
      </template>
    </EmptyState>

    <el-table
      v-else
      :data="strategies"
      stripe
      size="small"
      style="width: 100%"
      max-height="320"
    >
      <el-table-column prop="platform" label="平台" width="100">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.platform }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="code" label="策略代码" min-width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <code class="code-preview">{{ row.code?.slice(0, 60) }}...</code>
        </template>
      </el-table-column>
      <el-table-column prop="explanation" label="说明" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="handleView(row)">
            查看
          </el-button>
          <el-button text type="primary" size="small" @click="handleBacktest(row)">
            回测
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useStrategyStore } from '@/store/useStrategyStore'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import type { GenerateStrategyResult } from '@/api/strategy'

const router = useRouter()
const strategyStore = useStrategyStore()

const loading = ref(false)
const strategies = ref<GenerateStrategyResult[]>([])

async function loadStrategies() {
  loading.value = true
  try {
    await strategyStore.loadHistory()
    strategies.value = strategyStore.history.slice(0, 10)
  } catch {
    strategies.value = []
  } finally {
    loading.value = false
  }
}

function handleView(row: GenerateStrategyResult) {
  strategyStore.currentCode = row.code
  strategyStore.currentExplanation = row.explanation
  router.push('/strategy-generator')
}

function handleBacktest(row: GenerateStrategyResult) {
  router.push({ path: '/backtest', query: { strategy: row.code } })
}

onMounted(() => {
  loadStrategies()
})
</script>

<style lang="scss" scoped>
.recent-strategies {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 16px 20px;
  height: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.code-preview {
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
}
</style>