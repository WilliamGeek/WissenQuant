<template>
  <div class="kronos-prediction-page">
    <div class="page-header">
      <h2 class="page-title">Kronos 预测</h2>
      <p class="page-desc">基于 Kronos-small/base 金融K线序列基础模型，预测未来K线走势</p>
      <ModelSelector class="model-selector" />
    </div>

    <!-- 服务状态 -->
    <el-alert
      v-if="!store.serviceReady"
      title="Kronos 预测服务未就绪"
      type="warning"
      :description="'请确保 WSL2 中 Kronos 服务已启动 (端口 8101)'"
      show-icon
      closable
      class="service-alert"
    />

    <!-- 第一行：数据输入 + 预测参数 -->
    <!-- 第一行：数据输入 + 预测参数 -->
    <el-row :gutter="20">
      <!-- 左侧: 数据输入 -->
      <el-col :span="14">
        <PredictionInput @predict="handlePredict" />
      </el-col>

      <!-- 右侧: 参数 -->
      <el-col :span="10">
        <el-card class="param-card" shadow="hover">
          <template #header>
            <span class="card-title">预测参数</span>
          </template>
          <el-form label-width="130px" size="default" class="param-form">
            <el-form-item>
              <template #label>
                <span class="param-label">预测长度</span>
                <ParamTooltip
                  description="模型将预测的未来K线数量（期数）。每期代表一个时间单位（日/周/月），预测长度越大，不确定性越高。"
                  :recommendations="[
                    { scenario: '短线交易', value: '5 - 20期' },
                    { scenario: '中期分析', value: '20 - 60期' },
                    { scenario: '长期趋势', value: '60 - 120期' },
                  ]"
                />
              </template>
              <el-slider v-model="store.predLen" :min="5" :max="120" :step="5" />
            </el-form-item>
            <el-form-item>
              <template #label>
                <span class="param-label">采样温度 (T)</span>
                <ParamTooltip
                  description="控制预测的随机性程度。温度越高，预测结果越多样化但可能越不稳定；温度越低，预测越保守和确定。类似于生成式模型中的「创造力」调节。"
                  :recommendations="[
                    { scenario: '保守预测', value: '0.1 - 0.5' },
                    { scenario: '平衡模式（默认）', value: '0.7 - 1.0' },
                    { scenario: '探索性分析', value: '1.5 - 2.0' },
                    { scenario: '高波动市场', value: '1.5 - 3.0' },
                  ]"
                />
              </template>
              <el-slider v-model="store.temperature" :min="0.1" :max="3.0" :step="0.1" />
            </el-form-item>
            <el-form-item>
              <template #label>
                <span class="param-label">Top-P</span>
                <ParamTooltip
                  description="核采样(Nucleus Sampling)参数。模型从累积概率达到P的最小token集合中采样，过滤低概率的极端预测。值越小，预测越集中和确定。"
                  :recommendations="[
                    { scenario: '高确定性', value: '0.80 - 0.90' },
                    { scenario: '平衡采样（默认）', value: '0.90 - 0.95' },
                    { scenario: '多样性探索', value: '0.95 - 1.00' },
                  ]"
                />
              </template>
              <el-slider v-model="store.topP" :min="0.5" :max="1.0" :step="0.05" />
            </el-form-item>
            <el-form-item>
              <template #label>
                <span class="param-label">采样次数</span>
                <ParamTooltip
                  description="模型对同一段K线进行多次独立采样预测，最终取平均值作为输出。采样次数越多，预测结果越稳定、噪声越小，但推理时间线性增长。"
                  :recommendations="[
                    { scenario: '快速预览', value: '1 次（最快）' },
                    { scenario: '常规分析', value: '2 - 3 次' },
                    { scenario: '精细预测', value: '4 - 5 次（最稳定）' },
                  ]"
                />
              </template>
              <el-slider v-model="store.sampleCount" :min="1" :max="5" :step="1" :format-tooltip="(v: number) => `${v} 次`" />
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>

    <!-- 第二行：图表独占全宽 -->
    <el-row :gutter="20" class="chart-row">
      <el-col :span="24">
        <PredictionChart
          :loading="store.loading"
          :predictions="store.predictions"
          :historical-klines="store.klines"
          :historical-dates="store.historicalDates"
          :result="store.predictionResult"
          :error="store.error"
          @retry="handlePredict"
        />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
defineOptions({ name: 'KronosPrediction' })
import { useKronosStore } from '@/store/useKronosStore'
import PredictionInput from './components/PredictionInput.vue'
import PredictionChart from './components/PredictionChart.vue'
import ParamTooltip from './components/ParamTooltip.vue'
import ModelSelector from './components/ModelSelector.vue'

const store = useKronosStore()

onMounted(async () => {
  await store.checkHealth()
  if (store.serviceReady) {
    store.fetchModelInfo()
  }
})

function handlePredict() {
  store.runPrediction()
}
</script>

<style lang="scss" scoped>
.kronos-prediction-page {
  max-width: 100%;
  width: 100%;
  padding: 0 8px;
}

.page-header {
  margin-bottom: 12px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 8px 0;
}

.page-desc {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

.model-selector {
  margin-top: 8px;
}

.service-alert {
  margin-bottom: 12px;
}

.param-card {
  margin-bottom: 0;
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.chart-row {
  margin-top: 0;
}

.param-form :deep(.el-form-item__label) {
  display: flex;
  align-items: center;
  gap: 0;
}

.param-label {
  white-space: nowrap;
}

/* 减少el-form-item的默认margin，让参数卡片更紧凑 */
.param-form :deep(.el-form-item) {
  margin-bottom: 16px;
}
</style>