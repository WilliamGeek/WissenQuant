<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">资金流向</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="fundFlowData.type === 'market'">
      <el-row :gutter="16" class="flow-summary">
        <el-col :span="8">
          <div class="flow-card inflow">
            <div class="flow-label">总流入</div>
            <div class="flow-value">{{ formatMoney(fundFlowData.total_inflow) }}</div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="flow-card outflow">
            <div class="flow-label">总流出</div>
            <div class="flow-value">{{ formatMoney(fundFlowData.total_outflow) }}</div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="flow-card" :class="fundFlowData.net_flow != null && fundFlowData.net_flow >= 0 ? 'inflow' : 'outflow'">
            <div class="flow-label">净流入</div>
            <div class="flow-value">{{ formatMoney(fundFlowData.net_flow) }}</div>
          </div>
        </el-col>
      </el-row>
      <el-table :data="fundFlowData.sector_flows" stripe size="small" style="width:100%; margin-top:12px">
        <el-table-column prop="name" label="行业" width="120" />
        <el-table-column label="涨跌幅" width="90">
          <template #default="{ row }"><span :class="colorCls(row.change_pct)">{{ fmtPct(row.change_pct) }}</span></template>
        </el-table-column>
        <el-table-column label="净流入" width="100">
          <template #default="{ row }"><span :class="row.net_flow >= 0 ? 'up' : 'down'">{{ formatMoney(row.net_flow) }}</span></template>
        </el-table-column>
        <el-table-column prop="up_count" label="上涨" width="60" />
        <el-table-column prop="down_count" label="下跌" width="60" />
      </el-table>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFundFlow } from '@/api/marketData'
import type { FundFlowData } from '@/api/marketData'

const loading = ref(false)
const fundFlowData = ref<FundFlowData>({ type: 'market', date: '', total_inflow: 0, total_outflow: 0, net_flow: 0, sector_flows: [] })

function colorCls(pct: number) { return pct > 0 ? 'up' : pct < 0 ? 'down' : '' }
function fmtPct(v: number) { return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%` }
function formatMoney(v?: number): string {
  if (v == null) return '--'
  if (Math.abs(v) >= 1e8) return (v / 1e8).toFixed(2) + '亿'
  if (Math.abs(v) >= 1e4) return (v / 1e4).toFixed(2) + '万'
  return v.toFixed(0)
}

async function load() {
  loading.value = true
  try { fundFlowData.value = (await getFundFlow()).data } catch { fundFlowData.value = { type: 'market', total_inflow: 0, total_outflow: 0, net_flow: 0, sector_flows: [] } } finally { loading.value = false }
}

onMounted(load)
</script>

<style lang="scss" scoped>
.panel { }
.panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.panel-title { font-size: 14px; font-weight: 600; color: #303133; }
.loading { text-align: center; padding: 20px; color: #909399; }
.flow-summary { margin-bottom: 0; }
.flow-card { text-align: center; padding: 16px; border-radius: 6px; border: 1px solid #e4e7ed; background: #fff; }
.flow-label { font-size: 12px; color: #909399; margin-bottom: 4px; }
.flow-value { font-size: 18px; font-weight: 700; }
.inflow .flow-value { color: #f56c6c; }
.outflow .flow-value { color: #67c23a; }
.up { color: #f56c6c; font-weight: 600; }
.down { color: #67c23a; font-weight: 600; }
</style>
