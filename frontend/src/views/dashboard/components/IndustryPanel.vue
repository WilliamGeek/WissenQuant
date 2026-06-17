<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">行业板块排名</span>
      <span class="panel-count">共 {{ industryData.total }} 个行业</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <template v-else>
      <div class="rank-section">
        <h4 class="section-label">🔴 涨幅前列</h4>
        <el-table :data="industryData.top" stripe size="small" style="width:100%">
          <el-table-column prop="rank" label="#" width="50" />
          <el-table-column prop="name" label="行业" width="120" />
          <el-table-column label="涨跌幅" width="90">
            <template #default="{ row }"><span :class="colorCls(row.change_pct)">{{ fmtPct(row.change_pct) }}</span></template>
          </el-table-column>
          <el-table-column prop="up_count" label="上涨" width="60" />
          <el-table-column prop="down_count" label="下跌" width="60" />
          <el-table-column prop="leader" label="领涨股" width="100" />
          <el-table-column label="领涨涨幅" width="90">
            <template #default="{ row }"><span :class="colorCls(row.leader_change)">{{ fmtPct(row.leader_change) }}</span></template>
          </el-table-column>
        </el-table>
      </div>
      <div class="rank-section" style="margin-top:16px">
        <h4 class="section-label">🟢 跌幅前列</h4>
        <el-table :data="industryData.bottom" stripe size="small" style="width:100%">
          <el-table-column prop="rank" label="#" width="50" />
          <el-table-column prop="name" label="行业" width="120" />
          <el-table-column label="涨跌幅" width="90">
            <template #default="{ row }"><span :class="colorCls(row.change_pct)">{{ fmtPct(row.change_pct) }}</span></template>
          </el-table-column>
          <el-table-column prop="up_count" label="上涨" width="60" />
          <el-table-column prop="down_count" label="下跌" width="60" />
          <el-table-column prop="leader" label="领涨股" width="100" />
          <el-table-column label="领涨涨幅" width="90">
            <template #default="{ row }"><span :class="colorCls(row.leader_change)">{{ fmtPct(row.leader_change) }}</span></template>
          </el-table-column>
        </el-table>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getIndustryRanking } from '@/api/marketData'
import type { IndustryData } from '@/api/marketData'

const loading = ref(false)
const industryData = ref<IndustryData>({ top: [], bottom: [], total: 0 })

function colorCls(pct: number) { return pct > 0 ? 'up' : pct < 0 ? 'down' : '' }
function fmtPct(v: number) { return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%` }

async function load() {
  loading.value = true
  try { industryData.value = (await getIndustryRanking()).data } catch { industryData.value = { top: [], bottom: [], total: 0 } } finally { loading.value = false }
}

onMounted(load)
</script>

<style lang="scss" scoped>
.panel { }
.panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.panel-title { font-size: 14px; font-weight: 600; color: #303133; }
.panel-count { font-size: 12px; color: #909399; }
.loading { text-align: center; padding: 20px; color: #909399; }
.rank-section { }
.section-label { font-size: 13px; font-weight: 600; color: #606266; margin: 0 0 8px 0; }
.up { color: #f56c6c; font-weight: 600; }
.down { color: #67c23a; font-weight: 600; }
</style>
