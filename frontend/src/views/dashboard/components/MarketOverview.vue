<template>
  <div class="market-overview">
    <el-row :gutter="12">
      <!-- 上证指数 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('000001')" @click="goToChart('000001', '上证指数')">
          <div class="index-name">上证指数</div>
          <div class="index-price">{{ indexData['000001']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['000001']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['000001']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
      <!-- 深证成指 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('399001')" @click="goToChart('399001', '深证成指')">
          <div class="index-name">深证成指</div>
          <div class="index-price">{{ indexData['399001']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['399001']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['399001']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
      <!-- 沪深300 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('000300')" @click="goToChart('000300', '沪深300')">
          <div class="index-name">沪深300</div>
          <div class="index-price">{{ indexData['000300']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['000300']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['000300']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
      <!-- 创业板指 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('399006')" @click="goToChart('399006', '创业板指')">
          <div class="index-name">创业板指</div>
          <div class="index-price">{{ indexData['399006']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['399006']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['399006']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
      <!-- 科创50 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('000688')" @click="goToChart('000688', '科创50')">
          <div class="index-name">科创50</div>
          <div class="index-price">{{ indexData['000688']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['000688']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['000688']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
      <!-- 中证500 -->
      <el-col :span="4">
        <div class="index-card clickable" :class="indexClass('000905')" @click="goToChart('000905', '中证500')">
          <div class="index-name">中证500</div>
          <div class="index-price">{{ indexData['000905']?.price ?? '--' }}</div>
          <div class="index-change">
            <span>{{ formatPct(indexData['000905']?.change_pct) }}</span>
            <span class="index-amt">{{ formatAmt(indexData['000905']?.change_amt) }}</span>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMarketIndex } from '@/api/marketData'
import type { IndexItem } from '@/api/marketData'

const router = useRouter()
const indexData = ref<Record<string, IndexItem>>({})

function formatPct(val?: number): string {
  if (val === undefined || val === null) return '--'
  return `${val >= 0 ? '+' : ''}${val.toFixed(2)}%`
}

function formatAmt(val?: number): string {
  if (val === undefined || val === null) return ''
  return val >= 0 ? `+${val.toFixed(2)}` : val.toFixed(2)
}

function indexClass(code: string): string {
  const item = indexData.value[code]
  if (!item) return ''
  return item.change_pct >= 0 ? 'up' : 'down'
}

function goToChart(code: string, name: string) {
  router.push({ path: '/chart-analysis', query: { code, name, type: 'index' } })
}

async function loadData() {
  try {
    const res = await getMarketIndex()
    const map: Record<string, IndexItem> = {}
    for (const item of res.data) {
      map[item.code] = item
    }
    indexData.value = map
  } catch (e) {
    console.error('加载指数数据失败:', e)
  }
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.market-overview {
  margin-bottom: 16px;
}

.index-card {
  background: #fff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  padding: 12px 14px;
  text-align: center;
  transition: all 0.2s;

  &.clickable {
    cursor: pointer;

    &:hover {
      box-shadow: 0 4px 16px rgba(64, 158, 255, 0.15);
      border-color: #409eff;
      transform: translateY(-2px);
    }
  }

  &.up {
    border-left: 3px solid #f56c6c;
  }

  &.down {
    border-left: 3px solid #67c23a;
  }
}

.index-name {
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
}

.index-price {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 4px;
}

.index-change {
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;

  .index-card.up & {
    color: #f56c6c;
  }

  .index-card.down & {
    color: #67c23a;
  }
}

.index-amt {
  font-weight: 400;
  font-size: 12px;
  color: #909399;
}
</style>
