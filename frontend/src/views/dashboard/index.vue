<template>
  <div class="dashboard-page">
    <!-- 顶部日期显示 -->
    <div class="dashboard-header">
      <div class="header-left">
        <div class="date-display">{{ currentDate }}</div>
      </div>
    </div>

    <MarketOverview />

    <!-- 数据Tab区域（同花顺/Wind风格分类） -->
    <div class="data-tabs">
      <!-- 宏观市场 -->
      <div class="tab-category">
        <span class="category-label">宏观市场</span>
      </div>
      <el-tabs v-model="activeTab" type="border-card" class="market-tabs">
        <!-- 市场全景 -->
        <el-tab-pane label="市场全景" name="marketOverview">
          <div class="tab-content">
            <IndustryPanel />
          </div>
        </el-tab-pane>

        <!-- 热点追踪 -->
        <el-tab-pane label="热点追踪" name="hotTopics">
          <div class="tab-content">
            <HotStocksPanel />
            <el-divider />
            <LimitUpPanel />
            <el-divider />
            <DragonTigerPanel />
          </div>
        </el-tab-pane>

        <!-- 资金动向 -->
        <el-tab-pane label="资金动向" name="fundFlow">
          <div class="tab-content">
            <NorthboundPanel />
            <el-divider />
            <FundFlowPanel />
            <el-divider />
            <MarginTradingPanel />
            <el-divider />
            <BlockTradePanel />
          </div>
        </el-tab-pane>

        <!-- 筹码分布 -->
        <el-tab-pane label="筹码分布" name="chipDistribution">
          <div class="tab-content">
            <ShareholderCountPanel />
          </div>
        </el-tab-pane>
      </el-tabs>

      <!-- 个股分析 -->
      <div class="tab-category">
        <span class="category-label">个股分析</span>
        <div class="stock-selector-inline">
          <el-input
            v-model="selectedStock"
            placeholder="输入股票代码"
            size="small"
            style="width: 110px"
            @keyup.enter="onStockChange"
          />
          <el-button size="small" type="primary" @click="onStockChange">确认</el-button>
          <span class="stock-name" v-if="stockName">{{ stockName }}</span>
        </div>
      </div>
      <el-tabs v-model="activeStockTab" type="border-card" class="market-tabs">
        <!-- 基本面分析 -->
        <el-tab-pane label="基本面分析" name="fundamental">
          <div class="tab-content">
            <FinancialMetricsPanel :stock-code="selectedStock" />
            <el-divider />
            <ReportsPanel :stock-code="selectedStock" />
            <el-divider />
            <DividendPanel :stock-code="selectedStock" />
          </div>
        </el-tab-pane>

        <!-- 新闻资讯 -->
        <el-tab-pane label="新闻资讯" name="news">
          <div class="tab-content">
            <NewsPanel :stock-code="selectedStock" />
          </div>
        </el-tab-pane>
      </el-tabs>

      <!-- 我的关注 -->
      <div class="tab-category">
        <span class="category-label">我的关注</span>
      </div>
      <div class="standalone-panel">
        <WatchlistTable />
      </div>
    </div>

    <!-- 快速操作 -->
    <div class="quick-actions-bar">
      <el-row :gutter="12">
        <el-col :span="6">
          <el-button class="action-card" @click="$router.push('/strategy-generator')">
            <el-icon :size="28"><MagicStick /></el-icon>
            <span class="action-label">AI策略生成</span>
            <span class="action-desc">智能生成量化交易策略</span>
          </el-button>
        </el-col>
        <el-col :span="6">
          <el-button class="action-card" @click="$router.push('/chart-analysis')">
            <el-icon :size="28"><TrendCharts /></el-icon>
            <span class="action-label">图表分析</span>
            <span class="action-desc">K线图与技术指标分析</span>
          </el-button>
        </el-col>
        <el-col :span="6">
          <el-button class="action-card" @click="$router.push('/backtest')">
            <el-icon :size="28"><DataAnalysis /></el-icon>
            <span class="action-label">策略回测</span>
            <span class="action-desc">历史数据回测验证</span>
          </el-button>
        </el-col>
        <el-col :span="6">
          <el-button class="action-card" @click="$router.push('/model-training')">
            <el-icon :size="28"><Cpu /></el-icon>
            <span class="action-label">模型训练</span>
            <span class="action-desc">机器学习因子模型</span>
          </el-button>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
defineOptions({ name: 'Dashboard' })
import { MagicStick, TrendCharts, DataAnalysis, Cpu } from '@element-plus/icons-vue'
import MarketOverview from './components/MarketOverview.vue'
import WatchlistTable from './components/WatchlistTable.vue'
import DragonTigerPanel from './components/DragonTigerPanel.vue'
import HotStocksPanel from './components/HotStocksPanel.vue'
import IndustryPanel from './components/IndustryPanel.vue'
import LimitUpPanel from './components/LimitUpPanel.vue'
import FundFlowPanel from './components/FundFlowPanel.vue'
import NorthboundPanel from './components/NorthboundPanel.vue'
import MarginTradingPanel from './components/MarginTradingPanel.vue'
import BlockTradePanel from './components/BlockTradePanel.vue'
import ShareholderCountPanel from './components/ShareholderCountPanel.vue'
import FinancialMetricsPanel from './components/FinancialMetricsPanel.vue'
import ReportsPanel from './components/ReportsPanel.vue'
import DividendPanel from './components/DividendPanel.vue'
import NewsPanel from './components/NewsPanel.vue'

const activeTab = ref('marketOverview')
const activeStockTab = ref('chipDistribution')
const currentDate = ref('')
const selectedStock = ref('000001')
const stockName = ref('')
let timer: number | null = null

const weekDays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']

const updateDate = () => {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  const weekDay = weekDays[now.getDay()]
  currentDate.value = `${year}年${month}月${day}日 ${weekDay}`
}

const onStockChange = () => {
  const code = selectedStock.value.trim()
  if (!code) return
  stockName.value = code
}

onMounted(() => {
  updateDate()
  timer = window.setInterval(updateDate, 60000) // 每分钟更新一次
})

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
  }
})
</script>

<style lang="scss" scoped>
.dashboard-page {
  max-width: 100%;
}

.dashboard-header {
  display: flex;
  justify-content: flex-start;
  align-items: center;
  padding: 8px 0;

  .header-left {
    .date-display {
      font-size: 14px;
      font-weight: 600;
      color: #303133;
      background: #f0f2f5;
      padding: 4px 16px;
      border-radius: 6px;
      letter-spacing: 1px;
    }
  }
}

.data-tabs {
  margin-top: 12px;

  .tab-category {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;

    .category-label {
      font-size: 13px;
      font-weight: 600;
      color: #409eff;
      padding: 2px 12px;
      background: #ecf5ff;
      border-radius: 4px;
      border-left: 3px solid #409eff;
    }

    .stock-selector-inline {
      display: flex;
      align-items: center;
      gap: 6px;
      margin-left: 4px;

      .stock-name {
        font-size: 13px;
        color: #409eff;
        font-weight: 500;
      }
    }
  }
}

.market-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 0;
  }

  :deep(.el-tabs__content) {
    padding: 16px;
  }
}

.standalone-panel {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  padding: 16px;
}

.quick-actions-bar {
  margin-top: 16px;
}

.action-card {
  width: 100%;
  height: 90px;
  display: flex !important;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  border: 1px dashed #dcdfe6 !important;
  border-radius: 8px;
  background: #fff;
  transition: all 0.2s;

  &:hover {
    background: #ecf5ff;
    border-color: #409eff !important;
    color: #409eff;
  }
}

.action-label {
  font-size: 14px;
  font-weight: 600;
}

.action-desc {
  font-size: 11px;
  color: #909399;
  font-weight: 400;
}
</style>
