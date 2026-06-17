<template>
  <div class="editor-toolbar">
    <el-button-group>
      <el-button size="small" :icon="DocumentAdd" @click="$emit('save')">保存</el-button>
      <el-button size="small" :icon="CopyDocument" @click="handleCopy">复制</el-button>
      <el-button size="small" :icon="VideoPlay" @click="$emit('run')">运行</el-button>
      <el-button size="small" :icon="Download" @click="$emit('export')">导出</el-button>
    </el-button-group>
  </div>
</template>

<script setup lang="ts">
import { DocumentAdd, CopyDocument, VideoPlay, Download } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

defineEmits<{
  save: []
  run: []
  export: []
}>()

async function handleCopy() {
  try {
    await navigator.clipboard.writeText('')
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}
</script>

<style lang="scss" scoped>
.editor-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
}
</style>