<template>
  <div class="strategy-input">
    <div class="input-section">
      <label class="input-label">策略描述</label>
      <el-input
        v-model="description"
        type="textarea"
        :rows="5"
        placeholder="请输入你的策略需求，例如：基于均线交叉的趋势跟踪策略，当5日均线上穿20日均线时买入，下穿时卖出..."
        maxlength="1000"
        show-word-limit
      />
    </div>

    <div class="input-section">
      <label class="input-label">目标平台</label>
      <el-select v-model="platform" placeholder="选择量化平台" style="width: 100%">
        <el-option
          v-for="p in PLATFORMS"
          :key="p.value"
          :label="p.label"
          :value="p.value"
        />
      </el-select>
    </div>

    <div class="input-section">
      <label class="input-label">策略风格</label>
      <el-select v-model="style" placeholder="选择策略风格" style="width: 100%">
        <el-option
          v-for="s in STRATEGY_STYLES"
          :key="s.value"
          :label="s.label"
          :value="s.value"
        />
      </el-select>
    </div>

    <el-button
      type="primary"
      :loading="loading"
      :disabled="!canGenerate"
      style="width: 100%; margin-top: 8px"
      @click="handleGenerate"
    >
      {{ loading ? '生成中...' : '生成策略' }}
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useStrategyStore } from '@/store/useStrategyStore'
import { PLATFORMS, STRATEGY_STYLES } from '@/utils/constants'
import { ElMessage } from 'element-plus'

const emit = defineEmits<{
  generated: []
}>()

const strategyStore = useStrategyStore()

const description = ref('')
const platform = ref('python')
const style = ref('trend')

const loading = computed(() => strategyStore.loading)
const canGenerate = computed(() => description.value.trim().length >= 10)

async function handleGenerate() {
  if (!canGenerate.value) {
    ElMessage.warning('请至少输入10个字符的策略描述')
    return
  }
  try {
    await strategyStore.generate({
      description: description.value,
      platform: platform.value,
      style: style.value,
    })
    ElMessage.success('策略生成成功')
    emit('generated')
  } catch {
    // 错误已在 API 拦截器中处理
  }
}
</script>

<style lang="scss" scoped>
.strategy-input {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 20px;
}

.input-section {
  margin-bottom: 16px;
}

.input-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 6px;
}
</style>