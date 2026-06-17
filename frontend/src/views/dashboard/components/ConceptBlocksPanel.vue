<template>
  <div class="concept-blocks-panel">
    <div class="panel-header">
      <h3>概念板块归属</h3>
      <span class="stock-code" v-if="stockCode">{{ stockCode }}</span>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="isEmpty" class="empty">暂无数据</div>
    <div v-else class="blocks-container">
      <!-- 行业板块 -->
      <div class="block-section" v-if="data.industry && data.industry.length > 0">
        <h4>行业板块</h4>
        <div class="tags">
          <el-tag 
            v-for="(block, index) in data.industry" 
            :key="'industry-' + index"
            type="primary"
            size="medium"
            class="block-tag"
          >
            {{ block.name }}
            <span v-if="block.change_pct" class="change-pct">
              {{ formatChange(block.change_pct) }}
            </span>
          </el-tag>
        </div>
      </div>

      <!-- 概念板块 -->
      <div class="block-section" v-if="data.concept && data.concept.length > 0">
        <h4>概念板块</h4>
        <div class="tags">
          <el-tag 
            v-for="(block, index) in data.concept" 
            :key="'concept-' + index"
            type="success"
            size="medium"
            class="block-tag"
          >
            {{ block.name }}
            <span v-if="block.change_pct" class="change-pct">
              {{ formatChange(block.change_pct) }}
            </span>
          </el-tag>
        </div>
      </div>

      <!-- 地域板块 -->
      <div class="block-section" v-if="data.region && data.region.length > 0">
        <h4>地域板块</h4>
        <div class="tags">
          <el-tag 
            v-for="(block, index) in data.region" 
            :key="'region-' + index"
            type="warning"
            size="medium"
            class="block-tag"
          >
            {{ block.name }}
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { getConceptBlocks, type ConceptBlocksData } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const data = ref<ConceptBlocksData>({
  industry: [],
  concept: [],
  region: [],
  concept_tags: []
})
const loading = ref(false)

const isEmpty = computed(() => {
  return (!data.value.industry || data.value.industry.length === 0) &&
         (!data.value.concept || data.value.concept.length === 0) &&
         (!data.value.region || data.value.region.length === 0)
})

const formatChange = (change: string) => {
  const num = parseFloat(change)
  if (isNaN(num)) return ''
  return num >= 0 ? `+${num.toFixed(2)}%` : `${num.toFixed(2)}%`
}

const loadData = async () => {
  if (!props.stockCode) return
  loading.value = true
  try {
    const res = await getConceptBlocks(props.stockCode)
    data.value = res.data || { industry: [], concept: [], region: [], concept_tags: [] }
  } catch (e) {
    console.error('获取概念板块失败:', e)
    data.value = { industry: [], concept: [], region: [], concept_tags: [] }
  } finally {
    loading.value = false
  }
}

watch(() => props.stockCode, loadData)

onMounted(loadData)
</script>

<style scoped lang="scss">
.concept-blocks-panel {
  padding: 16px;

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;

    h3 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .stock-code {
      font-size: 12px;
      color: #909399;
    }
  }

  .loading,
  .empty {
    text-align: center;
    padding: 40px;
    color: #909399;
  }

  .blocks-container {
    .block-section {
      margin-bottom: 20px;

      h4 {
        margin: 0 0 12px 0;
        font-size: 14px;
        color: #606266;
        font-weight: 600;
      }

      .tags {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;

        .block-tag {
          cursor: default;

          .change-pct {
            margin-left: 4px;
            font-size: 11px;
          }
        }
      }
    }
  }
}
</style>
