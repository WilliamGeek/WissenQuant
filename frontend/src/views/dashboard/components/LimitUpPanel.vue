<template>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">涨停股</span>
      <span class="panel-count">{{ limitUpData.date }} 共 {{ limitUpData.total }} 只</span>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <el-table v-else :data="limitUpData.stocks.slice(0, 50)" stripe size="small" style="width:100%">
      <el-table-column prop="code" label="代码" width="80" />
      <el-table-column prop="name" label="名称" width="90" />
      <el-table-column label="涨幅" width="80">
        <template #default="{ row }"><span class="up">{{ row.change_pct.toFixed(2) }}%</span></template>
      </el-table-column>
      <el-table-column label="涨停价" width="80">
        <template #default="{ row }">{{ row.limit_up_price?.toFixed(2) ?? '--' }}</template>
      </el-table-column>
      <el-table-column prop="reason" label="涨停原因" min-width="180" show-overflow-tooltip />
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
import { getLimitUp } from '@/api/marketData'
import type { LimitUpData } from '@/api/marketData'

const router = useRouter()
const loading = ref(false)
const limitUpData = ref<LimitUpData>({ date: '', total: 0, stocks: [] })

async function load() {
  loading.value = true
  try { limitUpData.value = (await getLimitUp()).data } catch { limitUpData.value = { date: '', total: 0, stocks: [] } } finally { loading.value = false }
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
</style>
