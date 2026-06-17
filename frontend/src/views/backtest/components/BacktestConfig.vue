<template>
  <div class="backtest-config">
    <h3 class="config-title">回测配置</h3>

    <el-form
      ref="formRef"
      :model="config"
      :rules="rules"
      label-position="top"
      size="default"
    >
      <!-- 股票代码输入 -->
      <el-form-item label="股票代码" prop="stock_code">
        <div class="stock-row">
          <el-input
            v-model="config.stock_code"
            placeholder="如：600519"
            maxlength="6"
            class="stock-input"
            @keyup.enter="handleFetchData"
          />
          <el-button
            type="primary"
            :loading="dataLoading"
            :disabled="!canFetchData"
            @click="handleFetchData"
          >
            拉取数据
          </el-button>
        </div>
      </el-form-item>

      <!-- 日期选择 -->
      <el-form-item label="起始日期" prop="start_date">
        <div class="date-row">
          <el-date-picker
            v-model="config.start_date"
            type="date"
            placeholder="选择起始日期"
            value-format="YYYY-MM-DD"
            :shortcuts="dateShortcuts"
            style="flex: 1"
          />
          <el-button size="small" class="today-btn" @click="config.start_date = today">今</el-button>
        </div>
      </el-form-item>

      <el-form-item label="结束日期" prop="end_date">
        <div class="date-row">
          <el-date-picker
            v-model="config.end_date"
            type="date"
            placeholder="选择结束日期"
            value-format="YYYY-MM-DD"
            :shortcuts="dateShortcuts"
            style="flex: 1"
          />
          <el-button size="small" class="today-btn" @click="config.end_date = today">今</el-button>
        </div>
      </el-form-item>

      <!-- 初始资金 -->
      <el-form-item label="初始资金（元）" prop="initial_capital">
        <el-input-number
          v-model="config.initial_capital"
          :min="10000"
          :max="1000000000"
          :step="100000"
          controls-position="right"
          style="width: 100%"
        />
      </el-form-item>

      <!-- 复权方式 -->
      <el-form-item>
        <template #label>
          <span>复权方式</span>
          <el-tooltip
            placement="right"
            :show-after="200"
            popper-class="backtest-tooltip-popper"
          >
            <template #content>
              <div class="tooltip-body">
                <div class="tooltip-title">复权方式说明</div>
                <div class="tooltip-text">分红送股会导致股价出现缺口，复权可消除缺口以反映真实收益率。</div>
                <div class="tooltip-list">
                  <div class="tooltip-item"><span class="item-label">前复权</span><span class="item-desc">以当前价格为基准回溯调整历史，适合趋势分析和Kronos预测。</span></div>
                  <div class="tooltip-item"><span class="item-label">后复权</span><span class="item-desc">以上市首日价格为基准前推调整，适合计算累计收益率。</span></div>
                  <div class="tooltip-item"><span class="item-label">不复权</span><span class="item-desc">保留原始成交价格含分红缺口，适合日内交易和精确回测。</span></div>
                </div>
              </div>
            </template>
            <span class="question-icon">?</span>
          </el-tooltip>
        </template>
        <el-select v-model="config.adjust" style="width: 100%">
          <el-option label="前复权" value="qfq" />
          <el-option label="后复权" value="hfq" />
          <el-option label="不复权" value="none" />
        </el-select>
      </el-form-item>

      <!-- 策略代码 -->
      <el-form-item label="策略代码">
        <el-input
          v-model="config.strategy_code"
          type="textarea"
          :rows="3"
          placeholder="可选，粘贴策略代码或留空使用默认策略"
        />
      </el-form-item>

      <!-- 已训练模型选择（从模型仓库加载） -->
      <el-form-item label="已训练模型">
        <div class="model-select-row">
          <el-select
            v-model="config.model_id"
            placeholder="或无，从模型仓库选择已训练模型"
            clearable
            filterable
            style="flex: 1"
            :disabled="!!config.model_type"
          >
            <el-option
              v-for="m in trainedModels"
              :key="m.training_id"
              :label="`${m.name} (${m.model_type} · ${m.stock_code})`"
              :value="m.training_id"
            />
          </el-select>
          <el-button size="small" text type="primary" @click="loadTrainedModels" :loading="modelsLoading">
            刷新
          </el-button>
        </div>
      </el-form-item>

      <!-- 模型类型（即时训练） -->
      <el-form-item label="模型类型（即时训练）">
        <div class="model-select-with-help">
          <el-select
            v-model="config.model_type"
            placeholder="可选，选择模型类型即时训练"
            clearable
            style="flex: 1"
            :disabled="!!config.model_id"
          >
            <el-option
              v-for="m in MODEL_TYPES"
              :key="m.value"
              :label="m.label"
              :value="m.value"
            />
          </el-select>
          <el-tooltip
            v-if="config.model_type && MODEL_DESCRIPTIONS[config.model_type]"
            placement="right"
            :show-after="200"
            popper-class="model-tooltip-popper"
          >
            <template #content>
              <div class="tooltip-body">
                <div class="tooltip-title">{{ MODEL_TYPES.find(m => m.value === config.model_type)?.label }} 说明</div>
                <div class="tooltip-text">{{ MODEL_DESCRIPTIONS[config.model_type] }}</div>
              </div>
            </template>
            <span class="help-icon">?</span>
          </el-tooltip>
        </div>
        <div class="form-hint">
          与已训练模型互斥；选择后将即时训练模型生成信号
        </div>
      </el-form-item>

      <!-- 高级设置（可折叠） -->
      <el-collapse v-model="advancedOpen" class="advanced-collapse">
        <el-collapse-item name="advanced" title="高级设置">
          <el-form-item label="滑点">
            <div class="help-row">
              <el-input-number
                v-model="config.slippage"
                :min="0"
                :max="0.05"
                :step="0.001"
                :precision="3"
                controls-position="right"
                style="width: 100%"
              />
              <el-tooltip placement="right" :show-after="200" popper-class="backtest-tooltip-popper">
                <template #content>
                  <div class="tooltip-body">
                    <div class="tooltip-title">滑点</div>
                    <div class="tooltip-text">实际成交价与预期价格的偏差比例。买入时价格上浮，卖出时价格下浮。默认 0.2%。</div>
                  </div>
                </template>
                <span class="help-icon">?</span>
              </el-tooltip>
            </div>
          </el-form-item>

          <el-form-item label="佣金比例">
            <div class="help-row">
              <el-input-number
                v-model="config.commission_rate"
                :min="0"
                :max="0.01"
                :step="0.0001"
                :precision="5"
                controls-position="right"
                style="width: 100%"
              />
              <el-tooltip placement="right" :show-after="200" popper-class="backtest-tooltip-popper">
                <template #content>
                  <div class="tooltip-body">
                    <div class="tooltip-title">佣金比例</div>
                    <div class="tooltip-text">买卖双向收取，默认万分之二点五（0.00025），最低收费 5 元。</div>
                  </div>
                </template>
                <span class="help-icon">?</span>
              </el-tooltip>
            </div>
          </el-form-item>

          <el-form-item label="最低佣金（元）">
            <el-input-number
              v-model="config.commission_min"
              :min="0"
              :max="100"
              :step="1"
              :precision="0"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>

          <el-form-item label="印花税">
            <div class="help-row">
              <el-input-number
                v-model="config.stamp_duty_rate"
                :min="0"
                :max="0.01"
                :step="0.0001"
                :precision="5"
                controls-position="right"
                style="width: 100%"
              />
              <el-tooltip placement="right" :show-after="200" popper-class="backtest-tooltip-popper">
                <template #content>
                  <div class="tooltip-body">
                    <div class="tooltip-title">印花税</div>
                    <div class="tooltip-text">仅卖方收取，默认万分之五（0.0005）。2023年8月起减半征收。</div>
                  </div>
                </template>
                <span class="help-icon">?</span>
              </el-tooltip>
            </div>
          </el-form-item>
        </el-collapse-item>
      </el-collapse>

      <!-- 数据状态 -->
      <div v-if="dataReady" class="data-status">
        <el-tag type="success" size="small">
          已加载 {{ stockName }} · {{ dataPointCount }} 条数据
        </el-tag>
      </div>

      <el-button
        type="primary"
        :loading="loading"
        :disabled="!isValid"
        style="width: 100%"
        @click="handleRun"
      >
        {{ loading ? '回测运行中...' : '开始回测' }}
      </el-button>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { useBacktestStore } from '@/store/useBacktestStore'
import { DEFAULT_BACKTEST_CONFIG, MODEL_TYPES, MODEL_DESCRIPTIONS } from '@/utils/constants'
import { isValidStockCode, isValidDate } from '@/utils/validators'
import { ElMessage } from 'element-plus'
import type { BacktestConfig } from '@/api/backtest'
import { getKronosKline } from '@/api/kronos'
import { getRealtimeQuote as getStockQuote } from '@/api/stockData'
import { getModelList, type TrainedModel } from '@/api/modelRepo'

const emit = defineEmits<{
  executed: []
}>()

const backtestStore = useBacktestStore()
const formRef = ref<FormInstance>()

const advancedOpen = ref<string[]>([])

const config = reactive<BacktestConfig & {
  adjust: string
  model_id?: string
  slippage: number
  commission_rate: number
  commission_min: number
  stamp_duty_rate: number
}>({
  stock_code: '',
  start_date: DEFAULT_BACKTEST_CONFIG.start_date,
  end_date: DEFAULT_BACKTEST_CONFIG.end_date,
  initial_capital: DEFAULT_BACKTEST_CONFIG.initial_capital,
  strategy_code: '',
  model_type: undefined,
  model_id: undefined,
  adjust: 'qfq',
  slippage: 0.002,
  commission_rate: 0.00025,
  commission_min: 5,
  stamp_duty_rate: 0.0005,
})

const today = new Date().toISOString().slice(0, 10)
const dataLoading = ref(false)
const stockName = ref('')
const dataPointCount = ref(0)
const dataReady = ref(false)

// 已训练模型列表
const trainedModels = ref<TrainedModel[]>([])
const modelsLoading = ref(false)

async function loadTrainedModels() {
  modelsLoading.value = true
  try {
    trainedModels.value = await getModelList()
  } catch {
    // 静默失败
  } finally {
    modelsLoading.value = false
  }
}

const loading = computed(() => backtestStore.loading)

const canFetchData = computed(() => {
  return config.stock_code.length === 6 && /^\d+$/.test(config.stock_code)
})

const isValid = computed(() => {
  return (
    isValidStockCode(config.stock_code) &&
    isValidDate(config.start_date) &&
    isValidDate(config.end_date) &&
    (config.initial_capital ?? 0) > 0 &&
    config.start_date < config.end_date &&
    dataReady.value
  )
})

// 日期快捷选项
const dateShortcuts = [
  { text: '近1月', value: () => { const d = new Date(); d.setMonth(d.getMonth() - 1); return d } },
  { text: '近3月', value: () => { const d = new Date(); d.setMonth(d.getMonth() - 3); return d } },
  { text: '近1年', value: () => { const d = new Date(); d.setFullYear(d.getFullYear() - 1); return d } },
  { text: '近2年', value: () => { const d = new Date(); d.setFullYear(d.getFullYear() - 2); return d } },
]

const rules: FormRules = {
  stock_code: [
    { required: true, message: '请输入股票代码', trigger: 'blur' },
    { pattern: /^\d{6}$/, message: '股票代码格式不正确', trigger: 'blur' },
  ],
  start_date: [{ required: true, message: '请选择起始日期', trigger: 'change' }],
  end_date: [{ required: true, message: '请选择结束日期', trigger: 'change' }],
  initial_capital: [
    { required: true, message: '请输入初始资金', trigger: 'blur' },
    { type: 'number', min: 10000, message: '初始资金不能低于1万元', trigger: 'blur' },
  ],
}

// 拉取数据（复用 Kronos 模块的K线数据接口）
async function handleFetchData() {
  if (!canFetchData.value) return
  dataLoading.value = true
  try {
    // 计算天数
    const sd = new Date(config.start_date)
    const ed = new Date(config.end_date)
    const days = Math.max(Math.ceil((ed.getTime() - sd.getTime()) / (1000 * 60 * 60 * 24)) + 1, 60)

    // 1. 拉取K线数据（使用 Kronos 模块的接口，已验证可用）
    const kline = await getKronosKline(config.stock_code, days, config.adjust)

    // 2. 获取股票名称
    try {
      const quote = await getStockQuote(config.stock_code)
      stockName.value = quote?.name || config.stock_code
    } catch {
      stockName.value = config.stock_code
    }

    dataPointCount.value = kline.length
    dataReady.value = true
    ElMessage.success(`已加载 ${stockName.value} ${kline.length} 条数据`)
  } catch (e: any) {
    ElMessage.error(e.message || '拉取数据失败')
    dataReady.value = false
  } finally {
    dataLoading.value = false
  }
}

// 开始回测
async function handleRun() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  try {
    await backtestStore.execute({
      stock_code: config.stock_code,
      start_date: config.start_date,
      end_date: config.end_date,
      initial_capital: config.initial_capital,
      strategy_code: config.strategy_code || undefined,
      model_type: config.model_type || undefined,
      model_id: config.model_id || undefined,
      adjust: config.adjust,
      slippage: config.slippage,
      commission_rate: config.commission_rate,
      commission_min: config.commission_min,
      stamp_duty_rate: config.stamp_duty_rate,
    })
    ElMessage.success('回测完成')
    emit('executed')
  } catch {
    // 错误已在 API 拦截器中处理
  }
}

// 组件挂载时加载已训练模型列表
onMounted(loadTrainedModels)
</script>

<style lang="scss" scoped>
.backtest-config {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 20px;
}

.config-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 16px 0;
}

.stock-row {
  display: flex;
  gap: 8px;
}

.stock-input {
  flex: 1;
}

.date-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.today-btn {
  width: 32px;
  padding: 0;
  flex-shrink: 0;
}

.data-status {
  margin-bottom: 12px;
}

.advanced-collapse {
  margin-bottom: 12px;
  border: none;
  background: transparent;
  --el-collapse-border-color: transparent;
  --el-collapse-header-height: 36px;

  :deep(.el-collapse-item__header) {
    font-size: 13px;
    font-weight: 600;
    color: #606266;
    background: #f5f7fa;
    border-radius: 4px;
    padding: 0 8px;
    height: 32px;
    line-height: 32px;
  }

  :deep(.el-collapse-item__wrap) {
    border: none;
    background: transparent;
  }

  :deep(.el-collapse-item__content) {
    padding: 8px 0 4px;
  }
}

.model-select-with-help {
  display: flex;
  gap: 8px;
  align-items: center;
  width: 100%;
}

.help-row {
  display: flex;
  gap: 6px;
  align-items: center;
  width: 100%;
}

.help-row .el-input-number {
  flex: 1;
}

.help-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #909399;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  line-height: 1;
  cursor: help;
  user-select: none;
  transition: background 0.2s;
  flex-shrink: 0;

  &:hover {
    background: #409eff;
  }
}

.form-hint {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 4px;
  line-height: 1.4;
}

.question-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #909399;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  margin-left: 6px;
  cursor: help;
  user-select: none;
  transition: background 0.2s;

  &:hover {
    background: #409eff;
  }
}
</style>

<style lang="scss">
.backtest-tooltip-popper {
  max-width: 280px !important;
  padding: 6px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 12px;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }
}

.tooltip-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tooltip-title {
  font-weight: 700;
  color: #409eff;
  margin-bottom: 2px;
}

.tooltip-text {
  line-height: 1.5;
  color: #cfd3dc;
}

.tooltip-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tooltip-item {
  display: flex;
  gap: 6px;
  align-items: flex-start;
  line-height: 1.4;
}

.item-label {
  font-weight: 600;
  color: #67c23a;
  white-space: nowrap;
}

.item-desc {
  color: #cfd3dc;
}
</style>
