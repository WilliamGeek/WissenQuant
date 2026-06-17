<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">热点题材强势股</span>
      <span class="panel-count">共 {{ hotStocks.length }} 只</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <el-table v-else :data="hotStocks.slice(0, 50)" stripe size="small" style="width:100%">
      <el-table-column prop="code" label="代码" width="80" />
      <el-table-column prop="name" label="名称" width="90" />
      <el-table-column label="涨幅" width="80">
        <template #default="{ row }"><span :class="colorCls(row.change_pct)">{{ fmtPct(row.change_pct) }}</span></template>
      </el-table-column>
      <el-table-column prop="reason" label="题材归因" min-width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <el-tag v-for="tag in parseReason(row.reason)" :key="tag" size="small" style="margin-right:4px">{{ tag }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="成交额" width="100">
        <template #default="{ row }">{{ row.amount ? fmtAmt(row.amount) : '--' }}</template>
      </el-table-column>
      <el-table-column label="换手率" width="80">
        <template #default="{ row }">{{ row.turnover_pct ? row.turnover_pct.toFixed(2) + '%' : '--' }}</template>
      </el-table-column>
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
import { getHotStocks } from '@/api/marketData'
import type { HotStock } from '@/api/marketData'

const router = useRouter()
const loading = ref(false)
const hotStocks = ref<HotStock[]>([])

function colorCls(pct: number) { return pct > 0 ? 'up' : pct < 0 ? 'down' : '' }
function fmtPct(v: number) { return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%` }
function fmtAmt(v: number) { return v >= 1e8 ? (v / 1e8).toFixed(2) + '亿' : (v / 1e4).toFixed(0) + '万' }
function parseReason(reason: string): string[] {
  if (!reason) return []
  return reason.split(/[,;，；、]/).map(s => s.trim()).filter(Boolean)
}

async function load() {
  loading.value = true
  try { hotStocks.value = (await getHotStocks()).data } catch { hotStocks.value = [] } finally { loading.value = false }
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
