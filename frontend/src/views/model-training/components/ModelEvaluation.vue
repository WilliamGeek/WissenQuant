<template>
  <div class="model-evaluation">
    <EmptyState
      v-if="!trainingStatus && !evaluation"
      title="暂无训练任务"
      description="请在左侧配置模型参数后点击开始训练按钮"
    />

    <template v-else>
      <h3 class="eval-title">训练状态</h3>

      <div v-if="trainingStatus" class="status-card">
        <div class="status-header">
          <el-tag
            :type="statusTagType"
            size="default"
          >
            {{ statusLabel }}
          </el-tag>
          <span class="task-id">任务ID: {{ trainingStatus.id }}</span>
        </div>

        <el-progress
          :percentage="trainingStatus.progress * 100"
          :status="progressStatus"
          :stroke-width="16"
          text-inside
          style="margin-top: 12px"
        />

        <div v-if="trainingStatus.metrics" class="training-metrics">
          <div
            v-for="(val, key) in trainingStatus.metrics"
            :key="key"
            class="training-metric-item"
          >
            <span class="metric-key">{{ key }}</span>
            <span class="metric-val">{{ typeof val === 'number' ? val.toFixed(4) : val }}</span>
          </div>
        </div>

        <p v-if="trainingStatus?.error" class="error-text">{{ trainingStatus?.error }}</p>
      </div>

      <template v-if="evaluation">
        <h3 class="eval-title" style="margin-top: 20px">评估结果</h3>

        <el-row :gutter="12">
          <el-col :span="8">
            <DataCard
              title="IC"
              :formatted-value="evaluation.ic.toFixed(4)"
              :value-color="evaluation.ic > 0 ? '#f56c6c' : '#67c23a'"
            />
          </el-col>
          <el-col :span="8">
            <DataCard
              title="ICIR"
              :formatted-value="evaluation.icir.toFixed(4)"
            />
          </el-col>
          <el-col :span="8">
            <DataCard
              title="Rank IC"
              :formatted-value="evaluation.rank_ic.toFixed(4)"
            />
          </el-col>
        </el-row>

        <el-row :gutter="12" style="margin-top: 12px">
          <el-col :span="8">
            <DataCard
              title="年化收益"
              :formatted-value="formatPercent(evaluation.annual_return)"
              :value-color="getChangeColor(evaluation.annual_return)"
            />
          </el-col>
          <el-col :span="8">
            <DataCard
              title="夏普比率"
              :formatted-value="evaluation.sharpe_ratio.toFixed(2)"
            />
          </el-col>
          <el-col :span="8">
            <DataCard
              title="最大回撤"
              :formatted-value="formatPercent(evaluation.max_drawdown)"
              value-color="#f56c6c"
            />
          </el-col>
        </el-row>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useModelStore } from '@/store/useModelStore'
import DataCard from '@/components/common/DataCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatPercent, getChangeColor } from '@/utils/formatters'

const modelStore = useModelStore()

const trainingStatus = computed(() => modelStore.trainingStatus)
const evaluation = computed(() => modelStore.evaluation)

const statusLabel = computed(() => {
  const s = trainingStatus.value?.status
  const map: Record<string, string> = {
    pending: '等待中',
    running: '训练中',
    completed: '已完成',
    failed: '失败',
  }
  return map[s ?? ''] ?? s ?? '--'
})

const statusTagType = computed(() => {
  const s = trainingStatus.value?.status
  const map: Record<string, string> = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger',
  }
  return (map[s ?? ''] ?? 'info') as 'info' | 'warning' | 'success' | 'danger'
})

const progressStatus = computed(() => {
  if (trainingStatus.value?.status === 'failed') return 'exception'
  if (trainingStatus.value?.status === 'completed') return 'success'
  return undefined
})
</script>

<style lang="scss" scoped>
.model-evaluation {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 20px;
  min-height: 400px;
}

.eval-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
}

.status-card {
  padding: 16px;
  background: #fafafa;
  border-radius: 6px;
  border: 1px solid #ebeef5;
}

.status-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.task-id {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.training-metrics {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-top: 12px;
}

.training-metric-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: #fff;
  border-radius: 4px;
}

.metric-key {
  font-size: 12px;
  color: #909399;
}

.metric-val {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  font-family: monospace;
}

.error-text {
  color: #f56c6c;
  font-size: 13px;
  margin-top: 8px;
}
</style>