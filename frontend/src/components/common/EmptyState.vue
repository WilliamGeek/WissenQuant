<template>
  <div class="empty-state">
    <el-icon class="empty-icon" :size="48">
      <Document />
    </el-icon>
    <p class="empty-title">{{ title }}</p>
    <p v-if="description" class="empty-description">{{ description }}</p>
    <slot name="action" />
  </div>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  title?: string
  description?: string
}>(), {
  title: '暂无数据',
})
</script>

<style lang="scss" scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 0;
  gap: 8px;
}

.empty-icon {
  color: #dcdfe6;
}

.empty-title {
  font-size: 14px;
  color: #909399;
}

.empty-description {
  font-size: 12px;
  color: #c0c4cc;
}
</style>