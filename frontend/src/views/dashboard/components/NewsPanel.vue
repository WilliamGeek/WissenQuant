<template>
  <div class="news-panel">
    <div class="panel-header">
      <h3>实时新闻</h3>
      <el-radio-group v-model="newsType" size="small">
        <el-radio-button label="stock">个股</el-radio-button>
        <el-radio-button label="market">市场</el-radio-button>
      </el-radio-group>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="newsList.length === 0" class="empty">暂无数据</div>
    <div v-else class="news-list">
      <div v-for="(news, index) in newsList" :key="index" class="news-item">
        <div class="news-title">
          <a :href="news.url" target="_blank" rel="noopener">{{ news.title }}</a>
        </div>
        <div class="news-meta">
          <span class="news-time">{{ formatTime(news.time) }}</span>
          <span v-if="news.source" class="news-source">{{ news.source }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { getStockNews, getCLSTelegraph, type NewsItem } from '@/api/marketData'

const props = defineProps<{
  stockCode?: string
}>()

const newsType = ref<'stock' | 'market'>('stock')
const newsList = ref<NewsItem[]>([])
const loading = ref(false)

const formatTime = (time: string) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const loadNews = async () => {
  loading.value = true
  try {
    if (newsType.value === 'stock' && props.stockCode) {
      const res = await getStockNews(props.stockCode)
      newsList.value = res.data || []
    } else {
      const res = await getCLSTelegraph()
      newsList.value = res.data || []
    }
  } catch (e) {
    console.error('获取新闻失败:', e)
    newsList.value = []
  } finally {
    loading.value = false
  }
}

watch(newsType, loadNews)
watch(() => props.stockCode, loadNews)

onMounted(loadNews)
</script>

<style scoped lang="scss">
.newsPanel {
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
  }

  .loading,
  .empty {
    text-align: center;
    padding: 40px;
    color: #909399;
  }

  .news-list {
    .news-item {
      padding: 12px 0;
      border-bottom: 1px solid #e4e7ed;

      &:last-child {
        border-bottom: none;
      }

      .news-title {
        margin-bottom: 6px;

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

      .news-meta {
        display: flex;
        gap: 12px;
        font-size: 12px;
        color: #909399;

        .news-time {
          color: #606266;
        }
      }
    }
  }
}
</style>
