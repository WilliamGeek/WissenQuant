<template>
  <div class="backtest-page">
    <div class="page-header">
      <h2 class="page-title">策略回测</h2>
      <p class="page-desc">使用历史数据验证交易策略的有效性</p>
    </div>

    <el-row :gutter="20">
      <el-col :span="8">
        <BacktestConfig @executed="onExecuted" />
      </el-col>
      <el-col :span="16">
        <BacktestResult />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import BacktestConfig from './components/BacktestConfig.vue'
defineOptions({ name: 'Backtest' })
import BacktestResult from './components/BacktestResult.vue'

function onExecuted() {
  // BacktestResult 通过 store 自动获取最新数据
}
</script>

<style lang="scss" scoped>
.backtest-page {
  max-width: 1280px;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 6px 0;
}

.page-desc {
  font-size: 13px;
  color: #909399;
  margin: 0;
}
</style>