<template>
  <div class="model-selector">
    <span class="label">模型</span>
    <el-radio-group
      v-model="selectedModel"
      size="small"
      :disabled="store.switchingModel || !store.serviceReady"
      @change="handleModelChange"
    >
      <el-radio-button
        v-for="(name, key) in modelOptions"
        :key="key"
        :value="key"
      >
        {{ name }}
        <el-tooltip v-if="modelSpecs[key]" placement="top" :show-after="300">
          <template #content>
            <div class="model-spec-tooltip">
              <div>参数量: {{ modelSpecs[key].params }}</div>
              <div>层数: {{ modelSpecs[key].layers }}</div>
              <div>隐藏维度: {{ modelSpecs[key].hidden_dim }}</div>
              <div>上下文: {{ modelSpecs[key].context_len }}</div>
            </div>
          </template>
          <el-icon class="info-icon"><InfoFilled /></el-icon>
        </el-tooltip>
      </el-radio-button>
    </el-radio-group>
    <el-tag
      v-if="store.switchingModel"
      size="small"
      type="warning"
      class="status-tag"
      effect="plain"
    >
      切换中...
    </el-tag>
    <el-tag
      v-else-if="store.modelInfo?.current_model"
      :type="currentModelType"
      size="small"
      class="status-tag"
      effect="dark"
    >
      已加载
    </el-tag>
    <el-alert
      v-if="store.modelSwitchError"
      :title="store.modelSwitchError"
      type="error"
      size="small"
      closable
      class="error-alert"
      @close="store.modelSwitchError = null"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { InfoFilled } from '@element-plus/icons-vue'
import { useKronosStore } from '@/store/useKronosStore'

const store = useKronosStore()

const modelOptions: Record<string, string> = {
  small: 'Kronos-small',
  base: 'Kronos-base (满血)',
}

const modelSpecs: Record<string, { params: string; layers: number; hidden_dim: number; context_len: number }> = {
  small: { params: '24.7M', layers: 8, hidden_dim: 512, context_len: 512 },
  base: { params: '102.3M', layers: 12, hidden_dim: 768, context_len: 512 },
}

const selectedModel = computed(() => store.modelInfo?.current_model || 'small')
const currentModelType = computed(() => (store.modelInfo?.current_model === 'base' ? 'success' : 'primary'))

async function handleModelChange(modelKey: string | number) {
  const key = modelKey as 'small' | 'base'
  if (key === store.modelInfo?.current_model) return

  ElMessage.info(`正在切换到 ${modelOptions[key]}...`)
  await store.switchModel(key)

  if (store.modelSwitchError) {
    ElMessage.error(store.modelSwitchError)
  } else {
    ElMessage.success(`已切换到 ${modelOptions[key]}`)
  }
}

onMounted(() => {
  if (!store.modelInfo && store.serviceReady) {
    store.fetchModelInfo()
  }
})
</script>

<style lang="scss" scoped>
.model-selector {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;

  .label {
    font-size: 13px;
    color: #606266;
    font-weight: 500;
    white-space: nowrap;
  }

  .status-tag {
    margin-left: 4px;
  }

  .info-icon {
    margin-left: 4px;
    font-size: 12px;
    color: #909399;
    cursor: pointer;

    &:hover {
      color: #409eff;
    }
  }

  .error-alert {
    width: 100%;
    margin-top: 8px;
  }
}

.model-spec-tooltip {
  div {
    padding: 2px 0;
  }
}
</style>
