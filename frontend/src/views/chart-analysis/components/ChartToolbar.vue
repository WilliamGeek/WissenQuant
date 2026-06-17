<template>
  <div class="chart-toolbar">
    <el-radio-group v-model="period" size="small" @change="$emit('periodChange', period)">
      <el-radio-button label="日K">日K</el-radio-button>
      <el-radio-button label="周K">周K</el-radio-button>
      <el-radio-button label="月K">月K</el-radio-button>
    </el-radio-group>
    <el-button size="small" :icon="Refresh" circle @click="$emit('refresh')" />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'

const period = ref('日K')

defineEmits<{
  periodChange: [period: string]
  refresh: []
}>()
</script>

<style lang="scss" scoped>
.chart-toolbar { display: flex; align-items: center; gap: 12px; }
</style>