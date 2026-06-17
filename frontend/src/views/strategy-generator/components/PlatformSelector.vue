<template>
  <div class="platform-selector">
    <el-select :model-value="modelValue" @update:model-value="$emit('update:modelValue', $event)" placeholder="选择平台" style="width: 100%">
      <el-option v-for="p in PLATFORMS" :key="p.value" :label="p.label" :value="p.value" />
    </el-select>
  </div>
</template>

<script setup lang="ts">
import { PLATFORMS } from '@/utils/constants'

defineProps<{ modelValue: string }>()
defineEmits<{ 'update:modelValue': [value: string] }>()
</script>