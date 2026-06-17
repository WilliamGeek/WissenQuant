<template>
  <div class="watchlist-page">
    <!-- 顶部工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索股票代码/名称/拼音"
          :prefix-icon="Search"
          clearable
          style="width: 260px"
          @keyup.enter="handleSearch"
        >
          <template #append>
            <el-button :icon="Search" @click="handleSearch">搜索</el-button>
          </template>
        </el-input>

        <!-- 搜索结果下拉 -->
        <div v-if="searchResults.length > 0" class="search-results">
          <div
            v-for="item in searchResults"
            :key="item.code"
            class="search-item"
            @click="addFromSearch(item)"
          >
            <span class="search-code">{{ item.code }}</span>
            <span class="search-name">{{ item.name }}</span>
            <el-icon class="add-icon"><Plus /></el-icon>
          </div>
        </div>

        <el-button type="primary" :icon="Plus" @click="showAddDialog = true">
          添加自选
        </el-button>
        <el-button
          type="danger"
          :icon="Delete"
          :disabled="selectedCodes.length === 0"
          @click="handleBatchRemove"
        >
          批量删除({{ selectedCodes.length }})
        </el-button>
        <el-button :icon="Refresh" :loading="refreshing" @click="refreshData">
          刷新行情
        </el-button>
      </div>

      <div class="toolbar-right">
        <el-button text :icon="Setting" @click="showColumnDialog = true">
          显示列
        </el-button>
      </div>
    </div>

    <!-- 自选股表格（集思录风格） -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="watchlistData"
        stripe
        size="small"
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="40" fixed="left" />
        <el-table-column label="排序" width="60" fixed="left">
          <template #default="{ $index }">
            <div class="sort-btns">
              <el-button text size="small" :disabled="$index === 0" @click="handleMove($index, 'up')">
                <el-icon><ArrowUp /></el-icon>
              </el-button>
              <el-button text size="small" :disabled="$index === watchlistData.length - 1" @click="handleMove($index, 'down')">
                <el-icon><ArrowDown /></el-icon>
              </el-button>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="code" label="代码" width="90" fixed="left" sortable>
          <template #default="{ row }">
            <el-link type="primary" @click="goToChart(row.code)">{{ row.code }}</el-link>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="100" sortable />

        <el-table-column v-if="visibleColumns.price" prop="price" label="现价" width="90" sortable>
          <template #default="{ row }">
            <span :class="getChangeClass(row.change_pct)">{{ row.price?.toFixed(2) ?? '--' }}</span>
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.change_pct" label="涨跌幅" width="90" sortable>
          <template #default="{ row }">
            <span :class="getChangeClass(row.change_pct)">
              {{ row.change_pct !== undefined ? formatPct(row.change_pct) : '--' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.change" label="涨跌额" width="90" sortable>
          <template #default="{ row }">
            <span :class="getChangeClass(row.change_pct)">
              {{ row.change !== undefined ? formatNum(row.change, 2) : '--' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.volume" prop="volume" label="成交量" width="100" sortable>
          <template #default="{ row }">
            {{ row.volume ? formatVolume(row.volume) : '--' }}
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.turnover" label="成交额" width="100" sortable>
          <template #default="{ row }">
            {{ row.turnover ? formatTurnover(row.turnover) : '--' }}
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.pe" label="PE(TTM)" width="90" sortable>
          <template #default="{ row }">
            {{ row.pe ? row.pe.toFixed(2) : '--' }}
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.pb" label="PB" width="80" sortable>
          <template #default="{ row }">
            {{ row.pb ? row.pb.toFixed(2) : '--' }}
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.market_cap" label="总市值(亿)" width="110" sortable>
          <template #default="{ row }">
            {{ row.market_cap ? formatNum(row.market_cap, 2) : '--' }}
          </template>
        </el-table-column>

        <el-table-column v-if="visibleColumns.remark" label="备注" min-width="120">
          <template #default="{ row }">
            <div class="remark-cell" @click="openRemarkEdit(row)">
              <span v-if="row.remark" class="remark-text" :title="row.remark">{{ row.remark }}</span>
              <span v-else class="remark-placeholder">点击添加备注</span>
              <el-icon class="remark-edit-icon"><Edit /></el-icon>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="goToChart(row.code)">图表</el-button>
            <el-button text type="primary" size="small" @click="goToBacktest(row.code)">回测</el-button>
            <el-button text type="danger" size="small" @click="handleRemove(row.code)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && watchlistData.length === 0" description="暂无自选股，点击「添加自选」开始">
        <el-button type="primary" @click="showAddDialog = true">添加自选股</el-button>
      </el-empty>
    </div>

    <!-- 添加自选对话框 -->
    <el-dialog v-model="showAddDialog" title="添加自选股" width="400px">
      <el-form label-width="80px">
        <el-form-item label="股票代码">
          <el-input v-model="addCode" placeholder="输入6位股票代码" maxlength="6" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="addRemark" placeholder="可选备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="adding" @click="handleAdd">确定添加</el-button>
      </template>
    </el-dialog>

    <!-- 显示列设置对话框 -->
    <el-dialog v-model="showColumnDialog" title="显示列设置" width="300px">
      <el-checkbox-group v-model="enabledColumns">
        <el-checkbox v-for="col in allColumns" :key="col.key" :label="col.key">
          {{ col.label }}
        </el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button type="primary" @click="saveColumnConfig">确定</el-button>
      </template>
    </el-dialog>

    <!-- 备注编辑对话框 -->
    <el-dialog v-model="showRemarkDialog" title="编辑备注" width="400px">
      <el-form label-width="80px">
        <el-form-item label="股票代码">
          <el-input :model-value="editingRemarkCode" disabled />
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="editingRemark"
            type="textarea"
            :rows="3"
            placeholder="输入备注信息"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRemarkDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingRemark" @click="saveRemark">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Plus, Delete, Refresh, Setting, ArrowUp, ArrowDown, Edit } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getWatchlist, addWatchlist, removeWatchlist, removeBatchWatchlist,
  moveWatchlist, searchStock, updateWatchlist,
} from '@/api/watchlist'
import type { WatchlistItem } from '@/api/watchlist'

const router = useRouter()
const loading = ref(false)
const refreshing = ref(false)
const adding = ref(false)
const watchlistData = ref<WatchlistItem[]>([])
const selectedCodes = ref<string[]>([])

// 搜索
const searchKeyword = ref('')
const searchResults = ref<{ code: string; name: string }[]>([])

// 添加对话框
const showAddDialog = ref(false)
const addCode = ref('')
const addRemark = ref('')

// 显示列
const showColumnDialog = ref(false)
const allColumns = [
  { key: 'price', label: '现价' },
  { key: 'change_pct', label: '涨跌幅' },
  { key: 'change', label: '涨跌额' },
  { key: 'volume', label: '成交量' },
  { key: 'turnover', label: '成交额' },
  { key: 'pe', label: 'PE(TTM)' },
  { key: 'pb', label: 'PB' },
  { key: 'market_cap', label: '总市值' },
  { key: 'remark', label: '备注' },
]
const enabledColumns = ref<string[]>([])
const visibleColumns = computed(() => {
  const map: Record<string, boolean> = {}
  for (const col of allColumns) {
    map[col.key] = enabledColumns.value.includes(col.key)
  }
  return map
})

// 备注编辑
const showRemarkDialog = ref(false)
const editingRemarkCode = ref('')
const editingRemark = ref('')
const savingRemark = ref(false)

function openRemarkEdit(row: WatchlistItem) {
  editingRemarkCode.value = row.code
  editingRemark.value = row.remark || ''
  showRemarkDialog.value = true
}

async function saveRemark() {
  savingRemark.value = true
  try {
    await updateWatchlist(editingRemarkCode.value, { remark: editingRemark.value })
    ElMessage.success('备注已保存')
    showRemarkDialog.value = false
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存备注失败')
  } finally {
    savingRemark.value = false
  }
}

// 初始化显示列
const savedCols = localStorage.getItem('watchlist_columns')
if (savedCols) {
  try {
    enabledColumns.value = JSON.parse(savedCols)
  } catch {
    enabledColumns.value = allColumns.map(c => c.key)
  }
} else {
  enabledColumns.value = allColumns.map(c => c.key)
}

function saveColumnConfig() {
  localStorage.setItem('watchlist_columns', JSON.stringify(enabledColumns.value))
  showColumnDialog.value = false
}

// 工具函数
function getChangeClass(changePct?: number): string {
  if (changePct === undefined || changePct === null) return ''
  if (changePct > 0) return 'text-up'
  if (changePct < 0) return 'text-down'
  return ''
}

function formatPct(val: number): string {
  return `${val >= 0 ? '+' : ''}${val.toFixed(2)}%`
}

function formatNum(val: number, decimals: number): string {
  return val.toFixed(decimals)
}

function formatVolume(val: number): string {
  if (val >= 1e8) return (val / 1e8).toFixed(2) + '亿手'
  if (val >= 1e4) return (val / 1e4).toFixed(2) + '万手'
  return val.toFixed(0)
}

function formatTurnover(val: number): string {
  if (val >= 1e4) return (val / 1e4).toFixed(2) + '亿'
  return val.toFixed(0) + '万'
}

// 数据加载
async function loadData() {
  loading.value = true
  try {
    const res = await getWatchlist()
    watchlistData.value = res.data
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '加载自选股失败')
  } finally {
    loading.value = false
  }
}

async function refreshData() {
  refreshing.value = true
  try {
    await loadData()
    ElMessage.success('刷新成功')
  } finally {
    refreshing.value = false
  }
}

// 搜索
let searchTimer: ReturnType<typeof setTimeout>
watch(searchKeyword, (val) => {
  clearTimeout(searchTimer)
  if (!val || val.length < 1) {
    searchResults.value = []
    return
  }
  searchTimer = setTimeout(async () => {
    try {
      searchResults.value = await searchStock(val)
    } catch {
      searchResults.value = []
    }
  }, 300)
})

async function handleSearch() {
  if (!searchKeyword.value) return
  try {
    searchResults.value = await searchStock(searchKeyword.value)
  } catch {
    searchResults.value = []
  }
}

async function addFromSearch(item: { code: string; name: string }) {
  try {
    await addWatchlist(item.code)
    ElMessage.success(`已添加 ${item.name}(${item.code})`)
    searchResults.value = []
    searchKeyword.value = ''
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '添加失败')
  }
}

// 添加
async function handleAdd() {
  const code = addCode.value.trim()
  if (!code || code.length !== 6 || !code.match(/^\d{6}$/)) {
    ElMessage.warning('请输入6位数字股票代码')
    return
  }
  adding.value = true
  try {
    await addWatchlist(code, addRemark.value)
    ElMessage.success('添加成功')
    showAddDialog.value = false
    addCode.value = ''
    addRemark.value = ''
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '添加失败')
  } finally {
    adding.value = false
  }
}

// 移除
async function handleRemove(code: string) {
  try {
    await ElMessageBox.confirm('确定要移除该股票吗？', '提示', { type: 'warning' })
    await removeWatchlist(code)
    ElMessage.success('已移除')
    await loadData()
  } catch {
    // 取消
  }
}

// 批量移除
async function handleBatchRemove() {
  try {
    await ElMessageBox.confirm(`确定要移除选中的 ${selectedCodes.value.length} 只股票吗？`, '提示', { type: 'warning' })
    await removeBatchWatchlist(selectedCodes.value)
    ElMessage.success('批量移除成功')
    selectedCodes.value = []
    await loadData()
  } catch {
    // 取消
  }
}

// 移动
async function handleMove(index: number, direction: 'up' | 'down') {
  const code = watchlistData.value[index].code
  try {
    await moveWatchlist(code, direction)
    await loadData()
  } catch {
    ElMessage.error('移动失败')
  }
}

function handleSelectionChange(selection: WatchlistItem[]) {
  selectedCodes.value = selection.map(item => item.code)
}

function goToChart(code: string) {
  router.push({ path: '/chart-analysis', query: { code } })
}

function goToBacktest(code: string) {
  router.push({ path: '/backtest', query: { stock_code: code } })
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.watchlist-page {
  max-width: 100%;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  position: relative;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-results {
  position: absolute;
  top: 100%;
  left: 0;
  z-index: 1000;
  width: 320px;
  max-height: 300px;
  overflow-y: auto;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.search-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  cursor: pointer;
  transition: background 0.15s;

  &:hover {
    background: #ecf5ff;
  }
}

.search-code {
  font-family: 'Fira Code', monospace;
  font-size: 13px;
  color: #409eff;
  width: 70px;
}

.search-name {
  flex: 1;
  font-size: 13px;
  color: #303133;
}

.add-icon {
  color: #409eff;
}

.table-wrapper {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 16px;
}

.sort-btns {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.remark-cell {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background-color 0.2s;

  &:hover {
    background-color: #f5f7fa;
  }
}

.remark-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
}

.remark-placeholder {
  flex: 1;
  color: #909399;
  font-size: 13px;
}

.remark-edit-icon {
  color: #909399;
  font-size: 14px;
}

.text-up {
  color: #f56c6c;
  font-weight: 600;
}

.text-down {
  color: #67c23a;
  font-weight: 600;
}
</style>
