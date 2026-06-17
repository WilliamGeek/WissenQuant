<template>
  <div class="model-config">
    <h3 class="config-title">模型配置</h3>

    <el-form ref="formRef" :model="config" :rules="rules" label-position="top" size="default">
      <el-form-item label="模型类型">
        <div class="model-select-with-help">
          <el-select v-model="config.model_type" placeholder="选择模型类型" style="flex: 1">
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
          <el-option
            v-for="f in availableFactors"
            :key="f"
            :label="f"
            :value="f"
          />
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
import { getFactorList } from '@/api/model'
import { MODEL_TYPES, MODEL_DESCRIPTIONS } from '@/utils/constants'
import { isValidDate } from '@/utils/validators'
import { ElMessage } from 'element-plus'

const emit = defineEmits<{
  started: [id: string]
}>()

const modelStore = useModelStore()
const formRef = ref<FormInstance>()

const config = reactive({
  model_type: 'lightgbm' as 'lightgbm' | 'gru',
  train_start: '2023-01-01',
  train_end: '2024-06-30',
  valid_start: '2024-07-01',
  valid_end: '2024-12-31',
  factors: [] as string[],
})

const availableFactors = ref<string[]>([])
const factorsLoading = ref(false)

const loading = computed(() => modelStore.loading)
const isValid = computed(() => {
  return (
    config.model_type.length > 0 &&
    isValidDate(config.train_start) &&
    isValidDate(config.train_end) &&
    isValidDate(config.valid_start) &&
    isValidDate(config.valid_end) &&
    config.train_start < config.train_end &&
    config.valid_start < config.valid_end
  )
})

const rules: FormRules = {
  model_type: [{ required: true, message: '请选择模型类型', trigger: 'change' }],
  train_start: [{ required: true, message: '请选择训练起始日期', trigger: 'change' }],
  train_end: [{ required: true, message: '请选择训练结束日期', trigger: 'change' }],
  valid_start: [{ required: true, message: '请选择验证起始日期', trigger: 'change' }],
  valid_end: [{ required: true, message: '请选择验证结束日期', trigger: 'change' }],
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
    })
    ElMessage.success('模型训练已启动')
    emit('started', id)
  } catch {
    // 错误已在 API 拦截器中处理
  }
}

onMounted(() => {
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
</style>