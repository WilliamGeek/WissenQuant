<template>
  <el-card class="prediction-input-card" shadow="hover">
    <template #header>
      <div class="card-header-row">
        <span class="card-title">K线数据输入</span>
        <el-tag v-if="store.health" size="small" :type="store.serviceReady ? 'success' : 'warning'">
          {{ store.health.model }} · {{ store.health.device }}
        </el-tag>
      </div>
    </template>

    <!-- ═══ 股票代码输入 (a-stock-data) ═══ -->
    <div class="stock-section">
      <div class="stock-row">
        <el-input
          v-model="stockInput"
          placeholder="输入6位股票代码 (如 688017、000001)"
          :maxlength="6"
          class="stock-input"
          clearable
          @keyup.enter="handleStockFetch"
        />
        <el-button-group>
          <el-button
            type="primary"
            :loading="store.fetchingKline"
            :disabled="stockInput.length !== 6 || !isDigits(stockInput)"
            @click="handleStockFetch"
          >
            拉取数据
          </el-button>
          <el-button
            type="success"
            :loading="store.loading"
            :disabled="stockInput.length !== 6 || !isDigits(stockInput)"
            @click="handleStockPredict"
          >
            一键预测
          </el-button>
        </el-button-group>
      </div>

      <!-- 数据处理选项 -->
      <div class="data-options-row">
        <div class="option-item">
          <span class="option-label">复权方式</span>
          <ParamTooltip
            description="数据处理方式决定K线价格的计算口径。分红送股会导致股价出现缺口，复权可消除缺口以反映真实收益率。选择合适的方式可提高Kronos模型的预测准确性。"
            :recommendations="[
              { scenario: '前复权 (qfq)', value: '以当前价格为基准，回溯调整历史价格。适合趋势预测和走势分析，推荐Kronos预测使用。' },
              { scenario: '后复权 (hfq)', value: '以上市首日价格为基准，前推调整后续价格。适合计算累计收益率。' },
              { scenario: '不复权 (none)', value: '保留原始成交价格，含分红缺口。适合日内交易和精确回测。' },
            ]"
          />
          <el-select v-model="store.adjust" size="small" class="adjust-select">
            <el-option label="前复权" value="qfq" />
            <el-option label="后复权" value="hfq" />
            <el-option label="不复权" value="none" />
          </el-select>
        </div>
      </div>

      <!-- 数据拉取确认模块 -->
      <div v-if="lastFetchSuccess && store.stockCode" class="fetch-confirm">
        <el-alert title="数据获取成功" type="success" :closable="false" show-icon>
          <template #default>
            <div class="confirm-detail">
              <div class="confirm-line"><span class="confirm-label">股票</span><span class="confirm-value">{{ store.stockCode }}</span></div>
              <div class="confirm-line"><span class="confirm-label">周期</span><span class="confirm-value">日K线 · {{ adjustLabel }} · 请求 {{ store.stockDays }} 天</span></div>
              <div class="confirm-line"><span class="confirm-label">实际数据</span><span class="confirm-value">{{ store.klines.length }} 条 (将用于预测)</span></div>
              <div class="confirm-line"><span class="confirm-label">日期范围</span><span class="confirm-value">{{ dateRange.start }} 至 {{ dateRange.end }}</span></div>
              <div class="confirm-line" v-if="latestKline">
                <span class="confirm-label">最新价格</span>
                <span class="confirm-value">
                  开<span class="price-open">{{ latestKline.open.toFixed(2) }}</span>
                  高<span class="price-high">{{ latestKline.high.toFixed(2) }}</span>
                  低<span class="price-low">{{ latestKline.low.toFixed(2) }}</span>
                  收<span class="price-close">{{ latestKline.close.toFixed(2) }}</span>
                </span>
              </div>
            </div>
          </template>
        </el-alert>
        <div class="days-adjust-row">
          <span class="days-label">调整天数</span>
          <el-input-number
            v-model="store.stockDays"
            :min="30"
            :max="2000"
            :step="30"
            size="small"
            class="days-input"
          />
          <span class="days-unit">天 (修改后需重新拉取)</span>
        </div>
      </div>
      <div v-if="store.fetchingKline" class="fetching-hint">
        <el-icon class="is-loading"><Loading /></el-icon>
        通过 a-stock-data (mootdx) 拉取K线数据中...
      </div>
    </div>

    <el-divider />

    <!-- 输入方式选择 -->
    <el-radio-group v-model="inputMode" size="small" class="mode-switch">
      <el-radio-button value="manual">手动输入</el-radio-button>
      <el-radio-button value="paste">CSV粘贴</el-radio-button>
      <el-radio-button value="sample">示例数据</el-radio-button>
    </el-radio-group>

    <!-- 手动输入表格 -->
    <div v-if="inputMode === 'manual'" class="input-section">
      <div class="input-toolbar">
        <el-button size="small" type="primary" @click="addRow">添加行</el-button>
        <el-button size="small" @click="removeRow" :disabled="manualData.length <= 5">删除行</el-button>
        <el-button size="small" @click="clearAll">清空</el-button>
        <span class="row-count">共 {{ manualData.length }} 条</span>
      </div>
      <div class="table-wrapper">
        <el-table :data="manualData" border stripe size="small" height="320">
          <el-table-column prop="open" label="开盘" width="88">
            <template #default="{ row }">
              <el-input v-model="row.open" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column prop="high" label="最高" width="88">
            <template #default="{ row }">
              <el-input v-model="row.high" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column prop="low" label="最低" width="88">
            <template #default="{ row }">
              <el-input v-model="row.low" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column prop="close" label="收盘" width="88">
            <template #default="{ row }">
              <el-input v-model="row.close" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column prop="volume" label="成交量" min-width="110">
            <template #default="{ row }">
              <el-input v-model="row.volume" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" min-width="120">
            <template #default="{ row }">
              <el-input v-model="row.amount" size="small" controls-position="right" />
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- CSV粘贴 -->
    <div v-else-if="inputMode === 'paste'" class="input-section">
      <el-input
        v-model="csvText"
        type="textarea"
        :rows="12"
        placeholder="粘贴CSV格式K线数据 (open,high,low,close,volume,amount)"
      />
      <el-button size="small" type="primary" class="mt-8" @click="parseCSV" :disabled="!csvText.trim()">
        解析 CSV
      </el-button>
      <span v-if="csvParsed" class="parse-info">已解析 {{ manualData.length }} 条K线数据</span>
    </div>

    <!-- 示例数据 -->
    <div v-else class="input-section">
      <el-alert
        title="将使用随机生成的示例K线数据进行预测"
        type="info"
        :closable="false"
        show-icon
      />
      <div class="sample-params">
        <el-form-item label="数据条数">
          <el-input-number v-model="sampleCount" :min="50" :max="500" :step="50" />
        </el-form-item>
        <el-button type="primary" @click="generateSample">生成示例数据</el-button>
      </div>
    </div>

    <!-- 预测按钮 -->
    <div class="action-row">
      <el-button
        type="primary"
        size="large"
        :loading="store.loading"
        :disabled="manualData.length < 10"
        @click="submitPredict"
      >
        {{ store.loading ? '预测中...' : `开始预测 (${manualData.length}条 → ${store.predLen}期)` }}
      </el-button>
      <span v-if="manualData.length < 10" class="hint-text">
        至少需要10条K线数据
      </span>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, reactive, watch, computed } from 'vue'
import { useKronosStore } from '@/store/useKronosStore'
import ParamTooltip from './ParamTooltip.vue'
import type { KlineDataPoint } from '@/types/kronos'

const emit = defineEmits<{ predict: [] }>()
const store = useKronosStore()

const inputMode = ref<'manual' | 'paste' | 'sample'>('manual')
const csvText = ref('')
const csvParsed = ref(false)
const sampleCount = ref(200)
const stockInput = ref('')
const lastFetchSuccess = ref(false)

/** 复权方式中文映射 */
const adjustLabel = computed(() => {
  const map: Record<string, string> = { none: '不复权', qfq: '前复权', hfq: '后复权' }
  return map[store.adjust] || store.adjust
})

/** 获取最新K线数据（数组最后一条） */
const latestKline = computed(() => {
  if (store.klines.length === 0) return null
  return store.klines[store.klines.length - 1]
})

/** 日期范围 */
const dateRange = computed(() => {
  if (store.historicalDates.length === 0) return { start: '', end: '' }
  return {
    start: store.historicalDates[0],
    end: store.historicalDates[store.historicalDates.length - 1],
  }
})

const manualData = reactive<KlineDataPoint[]>([
  { open: 100, high: 101, low: 99, close: 100.5, volume: 5000000, amount: 502500000 },
  { open: 100.5, high: 102, low: 100, close: 101.5, volume: 6000000, amount: 609000000 },
  { open: 101.5, high: 103, low: 101, close: 102, volume: 5500000, amount: 561000000 },
  { open: 102, high: 104, low: 101.5, close: 103.5, volume: 7000000, amount: 724500000 },
  { open: 103.5, high: 105, low: 103, close: 104, volume: 6500000, amount: 676000000 },
  { open: 104, high: 106, low: 103.5, close: 105.5, volume: 8000000, amount: 844000000 },
  { open: 105.5, high: 107, low: 105, close: 106, volume: 7500000, amount: 795000000 },
  { open: 106, high: 108, low: 105.5, close: 107.5, volume: 9000000, amount: 967500000 },
  { open: 107.5, high: 109, low: 107, close: 108, volume: 8500000, amount: 918000000 },
  { open: 108, high: 110, low: 107.5, close: 109.5, volume: 9500000, amount: 1040250000 },
])

function isDigits(s: string): boolean {
  return /^\d+$/.test(s)
}

// Sync data to store
watch(manualData, (val) => {
  store.setKlines([...val])
}, { deep: true, immediate: true })

// Sync store klines back to manualData when stock data is fetched
watch(() => store.klines, (val) => {
  if (val.length > 0 && val[0] !== manualData[0]) {
    manualData.length = 0
    manualData.push(...val.map(k => ({ ...k })))
  }
}, { deep: true })

async function handleStockFetch() {
  if (stockInput.value.length !== 6 || !isDigits(stockInput.value)) return
  lastFetchSuccess.value = false
  const ok = await store.fetchStockKline(stockInput.value, store.stockDays)
  lastFetchSuccess.value = ok
}

// 股票代码变更时清除确认状态
watch(stockInput, () => {
  lastFetchSuccess.value = false
})

async function handleStockPredict() {
  if (stockInput.value.length !== 6 || !isDigits(stockInput.value)) return
  emit('predict')
  await store.predictStockCode(stockInput.value)
}

function addRow() {
  const last = manualData[manualData.length - 1] || { close: 100, volume: 5000000, amount: 500000000 }
  manualData.push({
    open: last.close,
    high: last.close * 1.01,
    low: last.close * 0.99,
    close: last.close * 1.005,
    volume: last.volume,
    amount: last.amount,
  })
}

function removeRow() {
  if (manualData.length > 5) manualData.pop()
}

function clearAll() {
  manualData.length = 0
}

function parseCSV() {
  const lines = csvText.value.trim().split('\n')
  const parsed: KlineDataPoint[] = []
  for (const line of lines) {
    const parts = line.split(',').map(s => parseFloat(s.trim()))
    if (parts.length >= 5 && parts.every(n => !isNaN(n))) {
      parsed.push({
        open: parts[0],
        high: parts[1],
        low: parts[2],
        close: parts[3],
        volume: parts[4],
        amount: parts[5] || parts[3] * parts[4],
      })
    }
  }
  if (parsed.length > 0) {
    manualData.length = 0
    manualData.push(...parsed)
    csvParsed.value = true
  }
}

function generateSample() {
  const data: KlineDataPoint[] = []
  let price = 100
  for (let i = 0; i < sampleCount.value; i++) {
    const change = (Math.random() - 0.48) * 1.5
    price = Math.max(price + change, 1)
    const vol = Math.random() * 5e6 + 5e6
    data.push({
      open: price + (Math.random() - 0.5) * 0.3,
      high: price + Math.random() * 0.5,
      low: price - Math.random() * 0.5,
      close: price,
      volume: vol,
      amount: price * vol,
    })
  }
  manualData.length = 0
  manualData.push(...data)
}

function submitPredict() {
  emit('predict')
}
</script>

<style lang="scss" scoped>
.prediction-input-card {
  height: 100%;
}

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.stock-section {
  margin-bottom: 4px;
}

.stock-row {
  display: flex;
  gap: 8px;
}

.data-options-row {
  margin-top: 8px;
  display: flex;
  align-items: center;
  gap: 16px;
}

.option-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.option-label {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
}

.adjust-select {
  width: 105px;
}

.stock-input {
  flex: 1;
  max-width: 180px;
}

/* ═══ 数据拉取确认模块 ═══ */
.fetch-confirm {
  margin-top: 10px;
}

.confirm-detail {
  .confirm-line {
    display: flex;
    align-items: baseline;
    padding: 3px 0;
    font-size: 13px;
    line-height: 1.7;
  }

  .confirm-label {
    color: #606266;
    font-weight: 600;
    min-width: 70px;
    flex-shrink: 0;
  }

  .confirm-value {
    color: #303133;
    font-family: 'JetBrains Mono', 'Consolas', 'Menlo', monospace;
  }
}

.price-open  { color: #e6a23c; font-weight: 600; margin: 0 2px; }
.price-high  { color: #f56c6c; font-weight: 600; margin: 0 2px; }
.price-low   { color: #67c23a; font-weight: 600; margin: 0 2px; }
.price-close { color: #409eff; font-weight: 600; margin: 0 2px; }

.days-adjust-row {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.days-label {
  font-size: 12px;
  color: #909399;
}

.days-input {
  width: 110px;
}

.days-unit {
  font-size: 12px;
  color: #c0c4cc;
}

.fetching-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #409eff;
  display: flex;
  align-items: center;
  gap: 4px;
}

.mode-switch {
  margin-bottom: 12px;
}

.input-section {
  margin-top: 8px;
}

.input-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.row-count {
  margin-left: auto;
  font-size: 12px;
  color: #909399;
}

.table-wrapper {
  border-radius: 4px;
  overflow: hidden;
}

.mt-8 {
  margin-top: 8px;
}

.parse-info {
  margin-left: 12px;
  font-size: 12px;
  color: #67c23a;
}

.sample-params {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 12px;
}

.action-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.hint-text {
  font-size: 12px;
  color: #f56c6c;
}
</style>