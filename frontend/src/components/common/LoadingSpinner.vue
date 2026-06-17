<template>
  <div class="loading-spinner" v-if="visible">
    <el-icon class="spinner-icon" :size="size">
      <Loading />
    </el-icon>
    <span v-if="text" class="spinner-text">{{ text }}</span>
  </div>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  visible?: boolean
  text?: string
  size?: number
}>(), {
  visible: true,
  size: 32,
})
</script>

<style lang="scss" scoped>
.loading-spinner {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 0;
  gap: 12px;
}

.spinner-icon {
  animation: spin 1s linear infinite;
  color: #409eff;
}

.spinner-text {
  font-size: 14px;
  color: #909399;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>