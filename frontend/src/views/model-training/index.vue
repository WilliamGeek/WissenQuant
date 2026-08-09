<template>
  <div class="model-training-page">
    <div class="page-header">
      <h2 class="page-title">模型训练</h2>
      <p class="page-desc">使用机器学习模型挖掘Alpha因子，预测股票收益</p>
    </div>

    <el-row :gutter="20">
      <el-col :span="8">
        <ModelConfig @started="handleStarted" />
      </el-col>
      <el-col :span="16">
        <ModelEvaluation ref="evaluationRef" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
defineOptions({ name: 'ModelTraining' })
import { useModelStore } from '@/store/useModelStore'
import ModelConfig from './components/ModelConfig.vue'
import ModelEvaluation from './components/ModelEvaluation.vue'

const modelStore = useModelStore()
const evaluationRef = ref<InstanceType<typeof ModelEvaluation>>()

let pollTimer: ReturnType<typeof setInterval> | null = null

async function handleStarted(id: string) {
  if (pollTimer) {
    clearInterval(pollTimer)
  }

  pollTimer = setInterval(async () => {
    const done = await modelStore.pollStatus(id)
    if (done) {
      if (pollTimer) {
        clearInterval(pollTimer)
        pollTimer = null
      }
    }
  }, 2000)
}
</script>

<style lang="scss" scoped>
.model-training-page {
  max-width: 1280px;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 6px 0;
}

.page-desc {
  font-size: 13px;
  color: #909399;
  margin: 0;
}
</style>