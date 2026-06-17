<template>
  <div class="model-selector">
    <div class="model-select-row">
      <el-select :model-value="modelValue" @update:model-value="$emit('update:modelValue', $event)" placeholder="选择模型" clearable style="flex: 1">
        <el-option v-for="m in MODEL_TYPES" :key="m.value" :label="m.label" :value="m.value" />
      </el-select>
      <el-tooltip
        v-if="modelValue && MODEL_DESCRIPTIONS[modelValue]"
        placement="right"
        :show-after="200"
        popper-class="model-tooltip-popper"
      >
        <template #content>
          <div class="tooltip-body">
            <div class="tooltip-title">{{ MODEL_TYPES.find(m => m.value === modelValue)?.label }} 说明</div>
            <div class="tooltip-text">{{ MODEL_DESCRIPTIONS[modelValue] }}</div>
          </div>
        </template>
        <span class="help-icon">?</span>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup lang="ts">
import { MODEL_TYPES, MODEL_DESCRIPTIONS } from '@/utils/constants'

defineProps<{ modelValue: string | undefined }>()
defineEmits<{ 'update:modelValue': [value: string | undefined] }>()
</script>

<style lang="scss" scoped>
.model-select-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.help-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #909399;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  line-height: 1;
  cursor: help;
  user-select: none;
  transition: background 0.2s;
  flex-shrink: 0;

  &:hover {
    background: #409eff;
  }
}
</style>
