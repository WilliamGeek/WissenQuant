<template>
  <div v-if="hasError" class="error-boundary">
    <el-result icon="error" title="组件加载异常" :sub-title="errorMessage">
      <template #extra>
        <el-button type="primary" @click="reset">重新加载</el-button>
      </template>
    </el-result>
  </div>
  <slot v-else />
</template>

<script setup lang="ts">
import { ref, onErrorCaptured } from 'vue'

const hasError = ref(false)
const errorMessage = ref('')

onErrorCaptured((err: Error) => {
  hasError.value = true
  errorMessage.value = err.message || '未知错误'
  return false
})

function reset() {
  hasError.value = false
  errorMessage.value = ''
}
</script>

<style lang="scss" scoped>
.error-boundary {
  padding: 48px 0;
}
</style>