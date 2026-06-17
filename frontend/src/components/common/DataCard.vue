<template>
  <div class="data-card" :class="{ clickable: !!$attrs.onClick }">
    <div class="data-card-header">
      <span class="data-card-title">
        {{ title }}
        <el-tooltip v-if="tooltip" placement="top" :show-after="200" popper-class="datacard-tooltip-popper">
          <template #content>
            <div class="tooltip-body">
              <div class="tooltip-title">{{ title }} 说明</div>
              <div class="tooltip-text">{{ tooltip }}</div>
            </div>
          </template>
          <span class="data-card-help">?</span>
        </el-tooltip>
      </span>
      <el-tag v-if="tag" :type="tagType" size="small">{{ tag }}</el-tag>
    </div>
    <div class="data-card-body">
      <span class="data-card-value" :style="{ color: valueColor }">
        {{ formattedValue }}
      </span>
      <span v-if="unit" class="data-card-unit">{{ unit }}</span>
    </div>
    <div v-if="subtitle" class="data-card-footer">
      {{ subtitle }}
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  formattedValue: string | number
  unit?: string
  tag?: string
  tagType?: 'success' | 'warning' | 'danger' | 'info'
  valueColor?: string
  subtitle?: string
  tooltip?: string
}>()
</script>

<style lang="scss" scoped>
.data-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px 20px;
  border: 1px solid #e4e7ed;
  transition: box-shadow 0.2s;

  &.clickable:hover {
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
    cursor: pointer;
  }
}

.data-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.data-card-title {
  font-size: 13px;
  color: #909399;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.data-card-help {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #c0c4cc;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  line-height: 1;
  cursor: help;
  user-select: none;

  &:hover {
    background: #409eff;
  }
}

.data-card-body {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.data-card-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}

.data-card-unit {
  font-size: 13px;
  color: #c0c4cc;
}

.data-card-footer {
  margin-top: 8px;
  font-size: 12px;
  color: #c0c4cc;
}
</style>

<style lang="scss">
.datacard-tooltip-popper {
  max-width: 240px !important;
  padding: 6px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 12px;
  line-height: 1.5;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }
}

.datacard-tooltip-popper .tooltip-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.datacard-tooltip-popper .tooltip-title {
  font-weight: 700;
  color: #409eff;
  font-size: 12px;
}

.datacard-tooltip-popper .tooltip-text {
  color: #cfd3dc;
}
</style>