<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">龙虎榜（{{ dragonTigerData.date }}）</span>
      <span class="panel-count">共 {{ dragonTigerData.total_records }} 条</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <el-table v-else :data="dragonTigerData.stocks.slice(0, 50)" stripe size="small" style="width:100%">
      <el-table-column prop="code" label="代码" width="80" />
      <el-table-column prop="name" label="名称" width="90" />
      <el-table-column label="涨跌幅" width="80">
        <template #default="{ row }"><span :class="colorCls(row.change_pct)">{{ row.change_pct.toFixed(2) }}%</span></template>
      </el-table-column>
      <el-table-column label="成交额(万)" width="100">
        <template #default="{ row }">{{ row.amount_wan ? fmtNum(row.amount_wan) : '--' }}</template>
      </el-table-column>
      <el-table-column label="净买入(万)" width="100">
        <template #default="{ row }"><span :class="netCls(row.net_buy_wan)">{{ fmtNum(row.net_buy_wan) }}</span></template>
      </el-table-column>
      <el-table-column prop="reason" label="上榜原因" min-width="180" show-overflow-tooltip />
      <el-table-column label="操作" width="80">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="$router.push({ path: '/chart-analysis', query: { code: row.code } })">图表</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getDragonTiger } from '@/api/marketData'
import type { DragonTigerData } from '@/api/marketData'

const router = useRouter()
const loading = ref(false)
const dragonTigerData = ref<DragonTigerData>({ date: '', total_records: 0, stocks: [] })

function colorCls(pct: number) { return pct > 0 ? 'up' : pct < 0 ? 'down' : '' }
function netCls(val: number) { return val > 0 ? 'up' : val < 0 ? 'down' : '' }
function fmtNum(v: number) { return v >= 0 ? '+' + v.toFixed(1) : v.toFixed(1) }

async function load() {
  loading.value = true
  try { dragonTigerData.value = (await getDragonTiger()).data } catch { dragonTigerData.value = { date: '', total_records: 0, stocks: [] } } finally { loading.value = false }
}

onMounted(load)
</script>

<style lang="scss" scoped>
.panel { }
.panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.panel-title { font-size: 14px; font-weight: 600; color: #303133; }
.panel-count { font-size: 12px; color: #909399; }
.loading { text-align: center; padding: 20px; color: #909399; }
.up { color: #f56c6c; font-weight: 600; }
.down { color: #67c23a; font-weight: 600; }
</style>
