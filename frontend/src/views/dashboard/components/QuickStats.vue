<template>
  <div class="quick-stats">
    <el-row :gutter="12">
      <el-col :span="12">
        <DataCard title="策略总数" :formatted-value="stats.strategies" unit="个" />
      </el-col>
      <el-col :span="12">
        <DataCard title="回测次数" :formatted-value="stats.backtests" unit="次" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { reactive } from 'vue'
import DataCard from '@/components/common/DataCard.vue'

const stats = reactive({ strategies: 0, backtests: 0 })
</script>