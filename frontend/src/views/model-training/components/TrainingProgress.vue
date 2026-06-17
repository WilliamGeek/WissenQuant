<template>
  <div class="training-progress">
    <div class="progress-header">
      <span class="progress-label">训练进度</span>
      <el-tag :type="statusTagType" size="small">{{ statusText }}</el-tag>
    </div>
    <el-progress :percentage="progress" :status="progressStatus" :stroke-width="16" :text-inside="true" />
    <p v-if="error" class="error-msg">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
  progress: number
  error?: string
}>()

const statusText = computed(() => {
  const map: Record<string, string> = { pending: '等待中', running: '训练中', completed: '已完成', failed: '失败' }
  return map[props.status] || props.status
})

const statusTagType = computed(() => {
  const map: Record<string, string> = { pending: 'info', running: 'warning', completed: 'success', failed: 'danger' }
  return (map[props.status] || 'info') as 'info' | 'warning' | 'success' | 'danger'
})

const progressStatus = computed(() => {
  if (props.status === 'failed') return 'exception'
  if (props.status === 'completed') return 'success'
  return ''
})
</script>

<style lang="scss" scoped>
.training-progress { margin-bottom: 16px; }
.progress-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.progress-label { font-size: 14px; font-weight: 600; color: #303133; }
.error-msg { margin-top: 8px; font-size: 12px; color: #f56c6c; }
</style>