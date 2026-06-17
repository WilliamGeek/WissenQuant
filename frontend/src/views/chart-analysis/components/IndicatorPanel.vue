<template>
  <div class="indicator-panel">
    <el-checkbox-group :model-value="modelValue" @update:model-value="$emit('update:modelValue', $event)">
      <el-checkbox v-for="ind in INDICATORS" :key="ind.value" :label="ind.value" border size="small">{{ ind.label }}</el-checkbox>
    </el-checkbox-group>
  </div>
</template>

<script setup lang="ts">
import { INDICATORS } from '@/utils/constants'

defineProps<{ modelValue: string[] }>()
defineEmits<{ 'update:modelValue': [value: string[]] }>()
</script>

<style lang="scss" scoped>
.indicator-panel { display: flex; flex-wrap: wrap; gap: 6px; }
</style>