<template>
  <div class="model-config">
    <h3 class="config-title">模型配置</h3>

    <el-form ref="formRef" :model="config" :rules="rules" label-position="top" size="default">
      <el-form-item label="模型类型">
        <div class="model-select-with-help">
          <el-select v-model="config.model_type" placeholder="选择模型类型" style="flex: 1" @change="handleModelChange">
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
      </el-form-item>

      <!-- 超参数调节面板 -->
      <el-collapse v-if="currentHyperparams.length > 0" v-model="hyperparamCollapse" class="hyperparam-collapse">
        <el-collapse-item name="params">
          <template #title>
            <div class="collapse-title">
              <span class="collapse-label">参数调节</span>
              <el-tag size="small" type="info" class="collapse-tag">{{ currentHyperparams.length }} 个参数</el-tag>
              <el-tag v-if="paramsModified" size="small" type="warning" class="collapse-tag">已修改</el-tag>
            </div>
          </template>

          <!-- 按分组渲染参数 -->
          <div v-for="group in groupedHyperparams" :key="group.name" class="param-group">
            <div class="param-group-title">{{ group.name }}</div>
            <div v-for="param in group.params" :key="param.key" class="param-item">
              <div class="param-label-row">
                <span class="param-label">{{ param.label }}</span>
                <el-tooltip placement="right" :show-after="150" popper-class="hyperparam-tooltip-popper">
                  <template #content>
                    <div class="tooltip-body">
                      <div class="tooltip-title">{{ param.label }} ({{ param.key }})</div>
                      <div class="tooltip-section">
                        <span class="tooltip-key">功能说明：</span>{{ param.description }}
                      </div>
                      <div class="tooltip-section">
                        <span class="tooltip-key">推荐范围：</span>{{ param.range }}
                      </div>
                      <div class="tooltip-section">
                        <span class="tooltip-key">性能影响：</span>{{ param.impact }}
                      </div>
                      <div v-if="param.type === 'number'" class="tooltip-section">
                        <span class="tooltip-key">取值范围：</span>{{ param.min }} ~ {{ param.max }}（步长 {{ param.step }}）
                      </div>
                    </div>
                  </template>
                  <span class="help-icon small">?</span>
                </el-tooltip>
              </div>
              <div class="param-input-row">
                <el-input-number
                  v-if="param.type === 'number'"
                  v-model="hyperparams[param.key]"
                  :min="param.min"
                  :max="param.max"
                  :step="param.step"
                  :precision="param.step < 1 ? 4 : 0"
                  size="small"
                  controls-position="right"
                  style="width: 100%"
                  @change="handleParamChange"
                />
                <el-select
                  v-else
                  v-model="hyperparams[param.key]"
                  size="small"
                  style="width: 100%"
                  @change="handleParamChange"
                >
                  <el-option
                    v-for="opt in param.options"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </el-select>
              </div>
              <div v-if="param.type === 'number' && isParamInvalid(param)" class="param-error">
                值超出范围 [{{ param.min }}, {{ param.max }}]
              </div>
            </div>
          </div>

          <div class="param-actions">
            <el-button size="small" text @click="resetParams">恢复默认值</el-button>
          </div>
        </el-collapse-item>
      </el-collapse>

      <el-form-item label="训练起始日期" prop="train_start">
        <el-date-picker
          v-model="config.train_start"
          type="date"
          placeholder="选择训练起始日期"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="训练结束日期" prop="train_end">
        <el-date-picker
          v-model="config.train_end"
          type="date"
          placeholder="选择训练结束日期"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="验证起始日期" prop="valid_start">
        <el-date-picker
          v-model="config.valid_start"
          type="date"
          placeholder="选择验证起始日期"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="验证结束日期" prop="valid_end">
        <el-date-picker
          v-model="config.valid_end"
          type="date"
          placeholder="选择验证结束日期"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="因子选择">
        <el-select
          v-model="config.factors"
          multiple
          filterable
          placeholder="搜索并选择因子（可选，留空则使用全部）"
          style="width: 100%"
          :loading="factorsLoading"
          :disabled="factorsLoading"
          clearable
          collapse-tags
          collapse-tags-tooltip
          :max-collapse-tags="5"
        >
          <el-option-group
            v-for="group in factorGroups"
            :key="group.category"
            :label="`${group.category} (${group.factors.length})`"
          >
            <el-option
              v-for="factor in group.factors"
              :key="factor.name"
              :label="factor.name"
              :value="factor.name"
            >
              <div class="factor-option">
                <span class="factor-name">{{ factor.name }}</span>
                <el-tooltip
                  placement="right"
                  :show-after="200"
                  popper-class="factor-tooltip-popper"
                >
                  <template #content>
                    <div class="tooltip-body">
                      <div class="tooltip-title">{{ factor.name }}</div>
                      <div class="tooltip-section">
                        <span class="tooltip-key">分类：</span>{{ factor.category }}
                      </div>
                      <div class="tooltip-section">
                        <span class="tooltip-key">说明：</span>{{ factor.description }}
                      </div>
                      <div v-if="factor.formula" class="tooltip-section">
                        <span class="tooltip-key">公式：</span>
                        <code class="factor-formula">{{ factor.formula }}</code>
                      </div>
                    </div>
                  </template>
                  <span class="help-icon small">?</span>
                </el-tooltip>
              </div>
            </el-option>
          </el-option-group>
        </el-select>
        <div v-if="availableFactors.length > 0" class="factor-count">
          共 {{ availableFactors.length }} 个因子{{ config.factors.length > 0 ? `，已选 ${config.factors.length} 个` : '' }}
        </div>
      </el-form-item>

      <el-button
        type="primary"
        :loading="loading"
        :disabled="!isValid"
        style="width: 100%"
        @click="handleTrain"
      >
        {{ loading ? '训练启动中...' : '开始训练' }}
      </el-button>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, computed, onMounted } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { useModelStore } from '@/store/useModelStore'
import { getFactorList, type FactorInfo } from '@/api/model'
import { MODEL_TYPES, MODEL_DESCRIPTIONS, MODEL_HYPERPARAMS, getDefaultHyperparams, type HyperparamConfig } from '@/utils/constants'
import { isValidDate } from '@/utils/validators'
import { ElMessage } from 'element-plus'

const emit = defineEmits<{
  started: [id: string]
}>()

const modelStore = useModelStore()
const formRef = ref<FormInstance>()

const config = reactive({
  model_type: 'lightgbm' as string,
  train_start: '2023-01-01',
  train_end: '2024-06-30',
  valid_start: '2024-07-01',
  valid_end: '2024-12-31',
  factors: [] as string[],
})

const availableFactors = ref<FactorInfo[]>([])
const factorsLoading = ref(false)

// 按分类分组的因子列表
const factorGroups = computed(() => {
  const groups = new Map<string, FactorInfo[]>()
  for (const factor of availableFactors.value) {
    const category = factor.category || '其他'
    if (!groups.has(category)) {
      groups.set(category, [])
    }
    groups.get(category)!.push(factor)
  }
  // 转换为数组格式，按分类名称排序
  return Array.from(groups.entries())
    .map(([category, factors]) => ({ category, factors }))
    .sort((a, b) => a.category.localeCompare(b.category))
})

// ── 超参数状态 ──
const hyperparams = reactive<Record<string, number | string>>({})
const hyperparamCollapse = ref<string[]>([])
const paramsModified = ref(false)

const currentHyperparams = computed<HyperparamConfig[]>(() => {
  return MODEL_HYPERPARAMS[config.model_type] || []
})

const groupedHyperparams = computed(() => {
  const groups: Array<{ name: string; params: HyperparamConfig[] }> = []
  const groupMap = new Map<string, HyperparamConfig[]>()

  for (const param of currentHyperparams.value) {
    if (!groupMap.has(param.group)) {
      groupMap.set(param.group, [])
    }
    groupMap.get(param.group)!.push(param)
  }

  for (const [name, params] of groupMap) {
    groups.push({ name, params })
  }

  return groups
})

const loading = computed(() => modelStore.loading)

const isValid = computed(() => {
  const paramsValid = currentHyperparams.value.every(p => {
    if (p.type !== 'number') return true
    const val = hyperparams[p.key]
    if (val === undefined || val === null) return false
    const numVal = Number(val)
    if (isNaN(numVal)) return false
    if (p.min !== undefined && numVal < p.min) return false
    if (p.max !== undefined && numVal > p.max) return false
    return true
  })

  return (
    config.model_type.length > 0 &&
    isValidDate(config.train_start) &&
    isValidDate(config.train_end) &&
    isValidDate(config.valid_start) &&
    isValidDate(config.valid_end) &&
    config.train_start < config.train_end &&
    config.valid_start < config.valid_end &&
    paramsValid
  )
})

const rules: FormRules = {
  model_type: [{ required: true, message: '请选择模型类型', trigger: 'change' }],
  train_start: [{ required: true, message: '请选择训练起始日期', trigger: 'change' }],
  train_end: [{ required: true, message: '请选择训练结束日期', trigger: 'change' }],
  valid_start: [{ required: true, message: '请选择验证起始日期', trigger: 'change' }],
  valid_end: [{ required: true, message: '请选择验证结束日期', trigger: 'change' }],
}

function isParamInvalid(param: HyperparamConfig): boolean {
  if (param.type !== 'number') return false
  const val = hyperparams[param.key]
  if (val === undefined || val === null) return false
  const numVal = Number(val)
  if (isNaN(numVal)) return true
  if (param.min !== undefined && numVal < param.min) return true
  if (param.max !== undefined && numVal > param.max) return true
  return false
}

function handleModelChange() {
  // 加载新模型的默认超参数
  const defaults = getDefaultHyperparams(config.model_type)
  // 清空旧参数
  Object.keys(hyperparams).forEach(k => delete hyperparams[k])
  // 写入新默认值
  Object.assign(hyperparams, defaults)
  paramsModified.value = false

  // 自动展开参数面板
  if (currentHyperparams.value.length > 0) {
    hyperparamCollapse.value = ['params']
  } else {
    hyperparamCollapse.value = []
  }
}

function handleParamChange() {
  paramsModified.value = true
}

function resetParams() {
  const defaults = getDefaultHyperparams(config.model_type)
  Object.keys(hyperparams).forEach(k => delete hyperparams[k])
  Object.assign(hyperparams, defaults)
  paramsModified.value = false
  ElMessage.info('已恢复默认参数')
}

async function loadFactors() {
  factorsLoading.value = true
  try {
    availableFactors.value = await getFactorList()
  } catch {
    availableFactors.value = []
  } finally {
    factorsLoading.value = false
  }
}

async function handleTrain() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  try {
    const id = await modelStore.train({
      model_type: config.model_type,
      train_start: config.train_start,
      train_end: config.train_end,
      valid_start: config.valid_start,
      valid_end: config.valid_end,
      factors: config.factors.length > 0 ? config.factors : undefined,
      params: { ...hyperparams },
    })
    ElMessage.success('模型训练已启动')
    emit('started', id)
  } catch {
    // 错误已在 API 拦截器中处理
  }
}

onMounted(() => {
  // 初始化第一个模型的默认参数
  handleModelChange()
  loadFactors()
})
</script>

<style lang="scss" scoped>
.model-config {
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

.factor-count {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.factor-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  gap: 8px;
}

.factor-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}

.model-select-with-help {
  display: flex;
  gap: 8px;
  align-items: center;
  width: 100%;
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

  &.small {
    width: 15px;
    height: 15px;
    font-size: 10px;
  }
}

/* 超参数折叠面板 */
.hyperparam-collapse {
  margin-bottom: 18px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;

  :deep(.el-collapse-item__header) {
    padding: 0 12px;
    height: 42px;
    font-size: 13px;
    font-weight: 600;
    background: #f5f7fa;
  }

  :deep(.el-collapse-item__content) {
    padding: 12px;
  }

  :deep(.el-collapse-item__wrap) {
    border-bottom: none;
  }
}

.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapse-label {
  font-weight: 600;
  color: #303133;
}

.collapse-tag {
  font-size: 11px;
}

/* 参数分组 */
.param-group {
  margin-bottom: 12px;

  &:last-child {
    margin-bottom: 0;
  }
}

.param-group-title {
  font-size: 12px;
  font-weight: 600;
  color: #409eff;
  margin-bottom: 8px;
  padding-bottom: 4px;
  border-bottom: 1px solid #ebeef5;
}

.param-item {
  margin-bottom: 10px;

  &:last-child {
    margin-bottom: 0;
  }
}

.param-label-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}

.param-label {
  font-size: 12px;
  color: #606266;
  font-weight: 500;
}

.param-input-row {
  width: 100%;
}

.param-error {
  font-size: 11px;
  color: #f56c6c;
  margin-top: 2px;
}

.param-actions {
  margin-top: 8px;
  text-align: right;
}
</style>

<style lang="scss">
.model-tooltip-popper {
  max-width: 320px !important;
  padding: 8px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 12px;
  line-height: 1.6;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }
}

.model-tooltip-popper .tooltip-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.model-tooltip-popper .tooltip-title {
  font-weight: 700;
  color: #409eff;
  margin-bottom: 4px;
  font-size: 13px;
}

.model-tooltip-popper .tooltip-text {
  line-height: 1.6;
  color: #cfd3dc;
}

/* 超参数 tooltip 样式 */
.hyperparam-tooltip-popper {
  max-width: 360px !important;
  padding: 10px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 12px;
  line-height: 1.6;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }

  .tooltip-body {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .tooltip-title {
    font-weight: 700;
    color: #409eff;
    margin-bottom: 4px;
    font-size: 13px;
  }

  .tooltip-section {
    line-height: 1.6;
    color: #cfd3dc;
  }

  .tooltip-key {
    color: #67c23a;
    font-weight: 600;
  }
}

/* 因子 tooltip 样式 */
.factor-tooltip-popper {
  max-width: 400px !important;
  padding: 12px !important;
  background: #1d1e2b !important;
  border: 1px solid #30334a !important;
  border-radius: 8px !important;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4) !important;
  color: #e0e0e0 !important;
  font-size: 12px;
  line-height: 1.6;

  .el-popper__arrow::before {
    background: #1d1e2b !important;
    border-color: #30334a !important;
  }

  .tooltip-body {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .tooltip-title {
    font-weight: 700;
    color: #409eff;
    margin-bottom: 4px;
    font-size: 14px;
  }

  .tooltip-section {
    line-height: 1.6;
    color: #cfd3dc;
  }

  .tooltip-key {
    color: #67c23a;
    font-weight: 600;
  }

  .factor-formula {
    display: inline-block;
    background: rgba(64, 158, 255, 0.1);
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'Consolas', 'Monaco', monospace;
    font-size: 11px;
    color: #409eff;
    word-break: break-all;
  }
}
</style>
