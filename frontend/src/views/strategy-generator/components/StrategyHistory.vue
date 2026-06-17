<template>
  <div class="strategy-history">
    <h3 class="history-title">历史策略</h3>
    <LoadingSpinner v-if="loading" :size="16" />
    <EmptyState v-else-if="!items.length" title="暂无历史策略" description="生成策略后将显示在这里" />
    <el-table v-else :data="items" size="small" max-height="300" @row-click="handleClick">
      <el-table-column prop="explanation" label="描述" show-overflow-tooltip />
      <el-table-column prop="platform" label="平台" width="80" />
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useStrategyStore } from '@/store/useStrategyStore'
import type { GenerateStrategyResult } from '@/api/strategy'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'

const strategyStore = useStrategyStore()
const loading = ref(false)

const items = ref<GenerateStrategyResult[]>([])

async function load() {
  loading.value = true
  await strategyStore.loadHistory()
  items.value = strategyStore.history
  loading.value = false
}

function handleClick(row: any) {
  // 点击历史记录可查看详情
}

onMounted(load)
</script>

<style lang="scss" scoped>
.strategy-history { margin-top: 16px; }
.history-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 12px 0; }
</style>