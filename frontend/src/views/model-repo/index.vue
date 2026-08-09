<template>
  <div class="model-repo-page">
    <div class="page-header">
      <h2 class="page-title">模型仓库</h2>
      <p class="page-desc">管理已训练的模型，可重命名、删除，或在下一次回测中直接调用</p>
    </div>

    <div v-if="loading" class="loading-wrap">
      <el-skeleton :rows="3" animated />
    </div>

    <el-empty v-else-if="models.length === 0" description="暂无已训练模型，请先在【模型训练】模块训练模型">
      <el-button type="primary" @click="$router.push('/model-training')">前往模型训练</el-button>
    </el-empty>

    <div v-else class="model-list">
      <el-card
        v-for="m in models"
        :key="m.training_id"
        class="model-card"
        shadow="hover"
      >
        <div class="model-header">
          <div class="model-info">
            <template v-if="editingId === m.training_id">
              <el-input
                v-model="editName"
                size="small"
                style="width: 200px"
                @keyup.enter="handleRename(m.training_id)"
                @blur="handleRename(m.training_id)"
              />
            </template>
            <template v-else>
              <h4 class="model-name">{{ m.name }}</h4>
              <div class="model-meta">
                <el-tag :type="m.model_type === 'lightgbm' ? 'success' : 'primary'" size="small">
                  {{ m.model_type }}
                </el-tag>
                <span class="meta-text">{{ m.stock_code }} | {{ m.created_at?.slice(0, 10) }}</span>
              </div>
            </template>
          </div>
          <div class="model-actions">
            <el-button
              v-if="editingId === m.training_id"
              size="small"
              type="primary"
              @click="handleRename(m.training_id)"
            >
              确认
            </el-button>
            <el-button
              v-else
              size="small"
              text
              @click="startRename(m)"
            >
              重命名
            </el-button>
            <el-popconfirm
              title="确定删除此模型？"
              @confirm="handleDelete(m.training_id)"
            >
              <template #reference>
                <el-button size="small" text type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </div>

        <div class="model-metrics">
          <div class="metric-item">
            <span class="metric-label">IC</span>
            <span class="metric-value">{{ fmt(m.metrics?.ic) }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">ICIR</span>
            <span class="metric-value">{{ fmt(m.metrics?.icir) }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">Rank IC</span>
            <span class="metric-value">{{ fmt(m.metrics?.rank_ic) }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">年化收益</span>
            <span class="metric-value">{{ pct(m.metrics?.annual_return) }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">夏普</span>
            <span class="metric-value">{{ fmt(m.metrics?.sharpe_ratio) }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">最大回撤</span>
            <span class="metric-value negative">{{ pct(m.metrics?.max_drawdown) }}</span>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
defineOptions({ name: 'ModelRepo' })
import { ElMessage } from 'element-plus'
import {
  getModelList,
  renameModel,
  deleteModel,
  type TrainedModel,
} from '@/api/modelRepo'

const models = ref<TrainedModel[]>([])
const loading = ref(true)
const editingId = ref('')
const editName = ref('')

onMounted(loadModels)

async function loadModels() {
  loading.value = true
  try {
    models.value = await getModelList()
  } catch {
    ElMessage.error('加载模型列表失败')
  } finally {
    loading.value = false
  }
}

function startRename(m: TrainedModel) {
  editingId.value = m.training_id
  editName.value = m.name
}

async function handleRename(id: string) {
  const name = editName.value.trim()
  if (!name) {
    editingId.value = ''
    return
  }
  try {
    await renameModel(id, name)
    const item = models.value.find((m) => m.training_id === id)
    if (item) item.name = name
    ElMessage.success('重命名成功')
  } catch {
    ElMessage.error('重命名失败')
  } finally {
    editingId.value = ''
  }
}

async function handleDelete(id: string) {
  try {
    await deleteModel(id)
    models.value = models.value.filter((m) => m.training_id !== id)
    ElMessage.success('删除成功')
  } catch {
    ElMessage.error('删除失败')
  }
}

function fmt(v?: number) {
  if (v == null) return '—'
  return v.toFixed(4)
}

function pct(v?: number) {
  if (v == null) return '—'
  return (v * 100).toFixed(2) + '%'
}
</script>

<style lang="scss" scoped>
.model-repo-page {
  padding: 24px;
  max-width: 960px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 8px;
}

.page-desc {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.loading-wrap {
  padding: 24px 0;
}

.model-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.model-card {
  :deep(.el-card__body) {
    padding: 16px 20px;
  }
}

.model-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.model-name {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 6px;
}

.model-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.meta-text {
  font-size: 12px;
  color: #909399;
}

.model-actions {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}

.model-metrics {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
}

.metric-item {
  text-align: center;
}

.metric-label {
  display: block;
  font-size: 11px;
  color: #909399;
  margin-bottom: 2px;
}

.metric-value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  font-variant-numeric: tabular-nums;

  &.negative {
    color: #f56c6c;
  }
}
</style>