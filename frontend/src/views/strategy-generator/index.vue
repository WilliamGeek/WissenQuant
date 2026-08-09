<template>
  <div class="strategy-generator-page">
    <div class="page-header">
      <h2 class="page-title">策略生成与转换</h2>
      <p class="page-desc">AI 生成量化策略代码，并支持在 7 大主流量化平台间一键转换</p>
    </div>

    <!-- API 配置面板 -->
    <ApiConfig />

    <el-row :gutter="20">
      <!-- 左侧：策略生成输入 -->
      <el-col :span="8">
        <StrategyInput @generated="handleGenerated" />
      </el-col>
      <!-- 右侧：代码输出 + 转换器 -->
      <el-col :span="16">
        <CodeOutput ref="codeOutputRef" @convert="handleConvert" />
        <CodeConverter ref="converterRef" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
defineOptions({ name: 'StrategyGenerator' })
import StrategyInput from './components/StrategyInput.vue'
import CodeOutput from './components/CodeOutput.vue'
import CodeConverter from './components/CodeConverter.vue'
import ApiConfig from './components/ApiConfig.vue'

const codeOutputRef = ref<InstanceType<typeof CodeOutput>>()
const converterRef = ref<InstanceType<typeof CodeConverter>>()

function handleGenerated() {
  // CodeOutput 会通过 store 自动获取最新数据
}

async function handleConvert() {
  const code = codeOutputRef.value?.getCurrentCode()
  if (!code) return
  await converterRef.value?.doConvert(code)
}
</script>

<style lang="scss" scoped>
.strategy-generator-page {
  max-width: 1400px;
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
