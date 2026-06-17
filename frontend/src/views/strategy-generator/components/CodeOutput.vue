<template>
  <div class="code-output">
    <el-tabs v-model="activeTab" class="output-tabs">
      <el-tab-pane label="代码" name="code">
        <div v-if="!code" class="empty-hint">
          <EmptyState
            title="暂无代码"
            description="请在左侧输入策略描述并点击生成按钮"
          />
        </div>
        <div v-else class="code-wrapper">
          <div class="code-toolbar">
            <span class="code-platform">
              <el-tag size="small">{{ platform }}</el-tag>
            </span>
            <el-button text size="small" @click="handleCopy">
              <el-icon><DocumentCopy /></el-icon>
              复制代码
            </el-button>
            <el-button v-if="code" text size="small" type="primary" @click="handleConvert">
              <el-icon><Switch /></el-icon>
              转换
            </el-button>
          </div>
          <pre class="code-block"><code>{{ code }}</code></pre>
        </div>
      </el-tab-pane>
      <el-tab-pane label="说明" name="explanation">
        <div v-if="!explanation" class="empty-hint">
          <EmptyState
            title="暂无说明"
            description="策略生成后将在此显示详细说明"
          />
        </div>
        <div v-else class="explanation-content">
          {{ explanation }}
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { DocumentCopy, Switch } from '@element-plus/icons-vue'
import { useStrategyStore } from '@/store/useStrategyStore'
import EmptyState from '@/components/common/EmptyState.vue'
import { ElMessage } from 'element-plus'

const emit = defineEmits<{
  convert: []
}>()

const strategyStore = useStrategyStore()

const activeTab = ref('code')

const code = computed(() => strategyStore.currentCode)
const explanation = computed(() => strategyStore.currentExplanation)
const platform = computed(() => strategyStore.currentPlatform)

async function handleCopy() {
  if (!code.value) return
  try {
    await navigator.clipboard.writeText(code.value)
    ElMessage.success('代码已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 供父组件获取当前代码
function getCurrentCode(): string {
  return strategyStore.currentCode || ''
}

defineExpose({ getCurrentCode })

function handleConvert() {
  emit('convert')
}
</script>

<style lang="scss" scoped>
.code-output {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  min-height: 420px;
}

.output-tabs {
  padding: 0 16px;

  :deep(.el-tabs__header) {
    margin-bottom: 0;
  }
}

.empty-hint {
  padding: 40px 0;
}

.code-wrapper {
  position: relative;
}

.code-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #ebeef5;
  margin-bottom: 8px;
}

.code-block {
  background: #1e1e2e;
  color: #cdd6f4;
  padding: 16px;
  border-radius: 6px;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  line-height: 1.6;
  overflow-x: auto;
  max-height: 420px;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;

  code {
    background: transparent;
    color: inherit;
  }
}

.explanation-content {
  padding: 16px 0;
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
}
</style>