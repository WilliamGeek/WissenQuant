<template>
  <div class="reports-panel">
    <div class="panel-header">
      <h3>研报列表</h3>
      <span class="stock-code" v-if="stockCode">{{ stockCode }}</span>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="reports.length === 0" class="empty">暂无研报数据</div>
    <div v-else class="reports-list">
      <div v-for="(report, index) in reports" :key="index" class="report-item">
        <div class="report-title">
          <a :href="report.pdf_url" target="_blank" rel="noopener">{{ report.title }}</a>
        </div>
        <div class="report-meta">
          <span class="report-org">{{ report.org_name }}</span>
          <span class="report-rating" :class="getRatingClass(report.rating)">{{ report.rating }}</span>
          <span class="report-date">{{ report.publish_date }}</span>
        </div>
        <div class="report-eps" v-if="report.eps_this_year || report.eps_next_year">
          <span v-if="report.eps_this_year">今年EPS: {{ report.eps_this_year }}</span>
          <span v-if="report.eps_next_year">明年EPS: {{ report.eps_next_year }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { getStockReports, type ReportItem } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const reports = ref<ReportItem[]>([])
const loading = ref(false)

const getRatingClass = (rating: string) => {
  if (rating.includes('买入') || rating.includes('推荐')) return 'rating-buy'
  if (rating.includes('增持')) return 'rating-hold'
  if (rating.includes('中性')) return 'rating-neutral'
  return 'rating-default'
}

const loadReports = async () => {
  if (!props.stockCode) return
  loading.value = true
  try {
    const res = await getStockReports(props.stockCode)
    reports.value = res.data || []
  } catch (e) {
    console.error('获取研报失败:', e)
    reports.value = []
  } finally {
    loading.value = false
  }
}

watch(() => props.stockCode, loadReports)

onMounted(loadReports)
</script>

<style scoped lang="scss">
.reports-panel {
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

  .reports-list {
    .report-item {
      padding: 12px 0;
      border-bottom: 1px solid #e4e7ed;

      &:last-child {
        border-bottom: none;
      }

      .report-title {
        margin-bottom: 8px;

        a {
          color: #303133;
          text-decoration: none;
          font-size: 14px;
          line-height: 1.5;

          &:hover {
            color: #409eff;
          }
        }
      }

      .report-meta {
        display: flex;
        gap: 12px;
        font-size: 12px;
        color: #909399;
        align-items: center;

        .report-org {
          color: #606266;
        }

        .report-rating {
          padding: 2px 8px;
          border-radius: 4px;
          font-size: 11px;

          &.rating-buy {
            background: #fde2e2;
            color: #f56c6c;
          }

          &.rating-hold {
            background: #faecd8;
            color: #e6a23c;
          }

          &.rating-neutral {
            background: #e4e7ed;
            color: #909399;
          }
        }

        .report-date {
          color: #909399;
        }
      }

      .report-eps {
        margin-top: 6px;
        font-size: 12px;
        color: #606266;

        span {
          margin-right: 16px;
        }
      }
    }
  }
}
</style>
