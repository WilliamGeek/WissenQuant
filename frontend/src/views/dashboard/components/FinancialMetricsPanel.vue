<template>
  <div class="financial-metrics-panel">
    <div class="panel-header">
      <h3>核心财务指标</h3>
      <span class="report-date" v-if="data.report_date">报告期: {{ data.report_date }}</span>
    </div>

    <div class="metrics-grid">
      <!-- 盈利能力 -->
      <div class="metric-section">
        <h4>盈利能力</h4>
        <div class="metric-item">
          <span class="label">
            ROE
            <el-tooltip content="净资产收益率，衡量股东权益的收益水平。ROE = 净利润 / 净资产 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatPercent(data.roe_pct) }}</span>
        </div>
        <div class="metric-item">
          <span class="label">
            ROA
            <el-tooltip content="总资产收益率，衡量企业利用全部资产获利的能力。ROA = 净利润 / 总资产 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatPercent(data.roa_pct) }}</span>
        </div>
        <div class="metric-item">
          <span class="label">
            毛利率
            <el-tooltip content="销售毛利率，反映产品盈利能力。毛利率 = (营业收入 - 营业成本) / 营业收入 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatPercent(data.gross_margin_pct) }}</span>
        </div>
        <div class="metric-item">
          <span class="label">
            净利率
            <el-tooltip content="销售净利率，反映企业最终盈利能力。净利率 = 净利润 / 营业收入 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatPercent(data.net_margin_pct) }}</span>
        </div>
      </div>

      <!-- 成长能力 -->
      <div class="metric-section">
        <h4>成长能力</h4>
        <div class="metric-item">
          <span class="label">
            营收增长率
            <el-tooltip content="营业收入同比增长率，反映企业销售规模的扩张速度。增长率 = (本期营收 - 上期营收) / 上期营收 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span :class="['value', data.revenue_yoy_pct >= 0 ? 'up' : 'down']">
            {{ formatPercent(data.revenue_yoy_pct) }}
          </span>
        </div>
        <div class="metric-item">
          <span class="label">
            净利润增长率
            <el-tooltip content="归属于母公司净利润同比增长率，反映企业盈利能力的变化趋势。" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span :class="['value', data.net_profit_yoy_pct >= 0 ? 'up' : 'down']">
            {{ formatPercent(data.net_profit_yoy_pct) }}
          </span>
        </div>
      </div>

      <!-- 财务健康 -->
      <div class="metric-section">
        <h4>财务健康</h4>
        <div class="metric-item">
          <span class="label">
            资产负债率
            <el-tooltip content="负债总额占资产总额的比例，反映企业财务杠杆和偿债风险。资产负债率 = 总负债 / 总资产 × 100%" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatPercent(data.debt_ratio_pct) }}</span>
        </div>
        <div class="metric-item">
          <span class="label">
            总资产
            <el-tooltip content="企业拥有的全部资产总额，包括流动资产和非流动资产。" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatYi(data.total_assets_yi) }}亿</span>
        </div>
        <div class="metric-item">
          <span class="label">
            净资产
            <el-tooltip content="股东权益总额，即总资产减去总负债后的余额，代表股东实际拥有的资产价值。" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatYi(data.total_equity_yi) }}亿</span>
        </div>
      </div>

      <!-- 现金流 -->
      <div class="metric-section">
        <h4>现金流</h4>
        <div class="metric-item">
          <span class="label">
            经营现金流
            <el-tooltip content="经营活动产生的现金流量净额，反映企业主营业务的现金创造能力。" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatYi(data.op_cash_yi) }}亿</span>
        </div>
        <div class="metric-item">
          <span class="label">
            资本支出
            <el-tooltip content="购建固定资产、无形资产和其他长期资产支付的现金，反映企业的投资扩张力度。" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span class="value">{{ formatYi(data.capex_yi) }}亿</span>
        </div>
        <div class="metric-item">
          <span class="label">
            自由现金流
            <el-tooltip content="经营现金流减去资本支出后的余额，反映企业可自由支配的现金。自由现金流 = 经营现金流 - 资本支出" placement="top" :show-after="200" popper-class="metric-tooltip">
              <span class="tooltip-trigger">?</span>
            </el-tooltip>
          </span>
          <span :class="['value', (data.free_cash_flow_yi || 0) >= 0 ? 'up' : 'down']">
            {{ formatYi(data.free_cash_flow_yi || 0) }}亿
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { getFinancialMetrics, type FinancialMetrics } from '@/api/marketData'

const props = defineProps<{
  stockCode: string
}>()

const data = ref<FinancialMetrics>({
  report_date: '',
  total_assets_yi: 0,
  total_liabilities_yi: 0,
  total_equity_yi: 0,
  revenue_yi: 0,
  net_profit_yi: 0,
  operate_cost_yi: 0,
  op_cash_yi: 0,
  capex_yi: 0,
  roe_pct: 0,
  roa_pct: 0,
  gross_margin_pct: 0,
  net_margin_pct: 0,
  debt_ratio_pct: 0,
  revenue_yoy_pct: 0,
  net_profit_yoy_pct: 0,
})

const formatPercent = (value: number | undefined) => {
  if (value === undefined || value === null) return '0.00%'
  return `${value.toFixed(2)}%`
}

const formatYi = (value: number | undefined) => {
  if (value === undefined || value === null) return '0.00'
  return value.toFixed(2)
}

const loadMetrics = async () => {
  if (!props.stockCode) return
  try {
    const res = await getFinancialMetrics(props.stockCode)
    if (res.code === 0 && res.data) {
      data.value = res.data
    }
  } catch (e) {
    console.error('获取财务指标失败:', e)
  }
}

watch(() => props.stockCode, loadMetrics)

onMounted(loadMetrics)
</script>

<style scoped lang="scss">
.financial-metrics-panel {
  padding: 16px;

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;

    h3 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .report-date {
      font-size: 12px;
      color: #909399;
    }
  }

  .metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;

    @media (max-width: 1200px) {
      grid-template-columns: repeat(2, 1fr);
    }
  }

  .metric-section {
    background: #f5f7fa;
    padding: 16px;
    border-radius: 8px;

    h4 {
      margin: 0 0 12px 0;
      font-size: 14px;
      color: #606266;
      border-bottom: 1px solid #e4e7ed;
      padding-bottom: 8px;
    }

    .metric-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;

      .label {
        font-size: 13px;
        color: #909399;
        display: flex;
        align-items: center;
        gap: 4px;

        .tooltip-trigger {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 16px;
          height: 16px;
          border-radius: 50%;
          background: #c0c4cc;
          color: #fff;
          font-size: 11px;
          font-weight: 700;
          cursor: help;
          line-height: 1;
          flex-shrink: 0;
        }
      }

      .value {
        font-size: 14px;
        font-weight: 600;
        color: #303133;

        &.up {
          color: #f56c6c;
        }

        &.down {
          color: #67c23a;
        }
      }
    }
  }
}
</style>

<style lang="scss">
.metric-tooltip {
  max-width: 280px !important;
  background: #303133 !important;
  color: #fff !important;
  font-size: 12px !important;
  line-height: 1.6 !important;
  padding: 8px 12px !important;
  border-radius: 6px !important;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15) !important;
}
</style>
