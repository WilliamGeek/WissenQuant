<template>
  <div class="stock-selector">
    <el-autocomplete
      v-model="keyword"
      :fetch-suggestions="handleSearch"
      :trigger-on-focus="false"
      placeholder="输入股票代码或名称搜索，如：600519"
      clearable
      style="width: 100%"
      @select="handleSelect"
    >
      <template #default="{ item }">
        <div class="search-item">
          <span class="search-code">{{ item.code }}</span>
          <span class="search-name">{{ item.name }}</span>
        </div>
      </template>
    </el-autocomplete>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { searchStock } from '@/api/stockData'
import { useChartStore } from '@/store/useChartStore'
import { ElMessage } from 'element-plus'

const emit = defineEmits<{
  selected: [code: string]
}>()

const chartStore = useChartStore()

const keyword = ref('')

interface StockOption {
  code: string
  name: string
}

async function handleSearch(query: string, cb: (results: StockOption[]) => void) {
  if (!query || query.trim().length < 2) {
    cb([])
    return
  }
  try {
    const results = await searchStock(query.trim())
    cb(results || [])
  } catch {
    cb([])
  }
}

async function handleSelect(item: StockOption) {
  if (!item?.code) return
  keyword.value = `${item.code} ${item.name}`
  try {
    await chartStore.loadKline(item.code)
    await chartStore.loadQuote(item.code)
    emit('selected', item.code)
  } catch {
    ElMessage.error('加载股票数据失败')
  }
}

defineExpose({ keyword })
</script>

<style lang="scss" scoped>
.stock-selector {
  flex: 1;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-code {
  font-weight: 600;
  color: #303133;
  min-width: 70px;
}

.search-name {
  color: #909399;
  font-size: 13px;
}
</style>