<template>
  <el-tooltip
    placement="right"
    :show-after="200"
    :hide-after="0"
    popper-class="param-tooltip-popper"
  >
    <template #content>
      <div class="tooltip-content">
        <div class="tooltip-section">
          <div class="tooltip-section-title">功能说明</div>
          <p class="tooltip-desc">{{ description }}</p>
        </div>
        <div class="tooltip-section">
          <div class="tooltip-section-title">常用情景推荐值</div>
          <ul class="tooltip-list">
            <li v-for="rec in recommendations" :key="rec.scenario">
              <span class="rec-scenario">{{ rec.scenario }}</span>
              <span class="rec-value">{{ rec.value }}</span>
            </li>
          </ul>
        </div>
      </div>
    </template>
    <span class="param-question-icon" @click.stop>?</span>
  </el-tooltip>
</template>

<script setup lang="ts">
defineProps<{
  description: string
  recommendations: Array<{ scenario: string; value: string }>
}>()
</script>

<style lang="scss">
/* 全局样式，因为 el-tooltip 的 popper 挂载在 body 下 */
.param-tooltip-popper {
  max-width: 320px !important;
  padding: 4px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 13px;
  line-height: 1.6;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }
}
</style>

<style lang="scss" scoped>
.param-question-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #909399;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  margin-left: 6px;
  cursor: help;
  user-select: none;
  transition: background 0.2s;
  flex-shrink: 0;

  &:hover {
    background: #409eff;
  }
}

.tooltip-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.tooltip-section-title {
  font-size: 12px;
  font-weight: 700;
  color: #409eff;
  margin-bottom: 4px;
  letter-spacing: 0.5px;
}

.tooltip-desc {
  margin: 0;
  font-size: 12px;
  color: #cfd3dc;
  line-height: 1.7;
}

.tooltip-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.tooltip-list li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 3px 0;
  font-size: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);

  &:last-child {
    border-bottom: none;
  }
}

.rec-scenario {
  color: #a0a4b0;
}

.rec-value {
  color: #67c23a;
  font-weight: 600;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
}
</style>