<template>
  <div class="watchlist-table">
    <div class="table-toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索代码/名称"
          :prefix-icon="Search"
          clearable
          style="width: 220px"
          @keyup.enter="handleSearch"
        >
          <template #append>
            <el-button :icon="Search" @click="handleSearch" />
          </template>
        </el-input>
        <el-button type="primary" size="small" :icon="Plus" @click="showAddDialog = true">
          添加
        </el-button>
        <el-button size="small" :icon="Delete" :disabled="!selectedCodes.length" @click="handleBatchRemove">
          删除({{ selectedCodes.length }})
        </el-button>
        <el-button size="small" :icon="Refresh" :loading="loading" @click="loadData">
          刷新
        </el-button>
      </div>
      <!-- 搜索下拉 -->
      <div v-if="searchResults.length" class="search-dropdown">
        <div v-for="item in searchResults" :key="item.code" class="search-item" @click="addStock(item)">
          <span class="s-code">{{ item.code }}</span>
          <span class="s-name">{{ item.name }}</span>
          <el-icon><Plus /></el-icon>
        </div>
      </div>
    </div>

    <el-table :data="data" stripe size="small" style="width:100%" @selection-change="onSelect">
      <el-table-column type="selection" width="40" />
      <el-table-column label="" width="50">
        <template #default="{ $index }">
          <div class="row-move">
            <el-button text size="small" :disabled="$index === 0" @click="moveRow($index, 'up')">▲</el-button>
            <el-button text size="small" :disabled="$index === data.length - 1" @click="moveRow($index, 'down')">▼</el-button>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="code" label="代码" width="80">
        <template #default="{ row }">
          <el-link type="primary" @click="$router.push({ path: '/chart-analysis', query: { code: row.code } })">
            {{ row.code }}
          </el-link>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" width="90" />
      <el-table-column label="现价" width="80">
        <template #default="{ row }">
          <span :class="colorCls(row.change_pct)">{{ row.price?.toFixed(2) ?? '--' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="涨跌幅" width="80">
        <template #default="{ row }">
          <span :class="colorCls(row.change_pct)">{{ row.change_pct != null ? fmtPct(row.change_pct) : '--' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="成交额" width="90">
        <template #default="{ row }">
          {{ row.turnover ? fmtAmt(row.turnover) : '--' }}
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="100" show-overflow-tooltip>
        <template #default="{ row }">
          <div class="remark-cell" @click="openRemarkEdit(row)">
            <span v-if="row.remark" class="remark-text">{{ row.remark }}</span>
            <span v-else class="remark-placeholder">点击添加备注</span>
            <el-icon class="remark-edit-icon"><Edit /></el-icon>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="$router.push({ path: '/chart-analysis', query: { code: row.code } })">图表</el-button>
          <el-button text type="danger" size="small" @click="removeOne(row.code)">移除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && data.length === 0" description="暂无自选股" />

    <!-- 添加对话框 -->
    <el-dialog v-model="showAddDialog" title="添加自选股" width="360px">
      <el-input v-model="addCode" placeholder="6位股票代码" maxlength="6" />
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="adding" @click="handleAdd">确定</el-button>
      </template>
    </el-dialog>

    <!-- 备注编辑对话框 -->
    <el-dialog v-model="showRemarkDialog" title="编辑备注" width="500px">
      <el-form label-width="80px">
        <el-form-item label="股票代码">
          <span style="font-family: monospace; color: #409eff">{{ editingRemarkCode }}</span>
        </el-form-item>
        <el-form-item label="备注内容">
          <el-input
            v-model="editingRemark"
            type="textarea"
            :rows="5"
            placeholder="请输入备注内容（最多200字）"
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
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Plus, Delete, Refresh, Edit } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getWatchlist, addWatchlist, removeWatchlist, removeBatchWatchlist, moveWatchlist, searchStock, updateWatchlist } from '@/api/watchlist'
import type { WatchlistItem } from '@/api/watchlist'

const router = useRouter()
const loading = ref(false)
const adding = ref(false)
const data = ref<WatchlistItem[]>([])
const selectedCodes = ref<string[]>([])
const searchKeyword = ref('')
const searchResults = ref<{ code: string; name: string }[]>([])
const showAddDialog = ref(false)
const addCode = ref('')

// 备注相关
const showRemarkDialog = ref(false)
const editingRemarkCode = ref('')
const editingRemark = ref('')
const savingRemark = ref(false)

function colorCls(pct?: number) {
  if (pct == null) return ''
  return pct > 0 ? 'up' : pct < 0 ? 'down' : ''
}
function fmtPct(v: number) { return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%` }
function fmtAmt(v: number) { return v >= 1e4 ? (v / 1e4).toFixed(2) + '亿' : v.toFixed(0) + '万' }

async function loadData() {
  loading.value = true
  try { data.value = (await getWatchlist()).data } catch { data.value = [] } finally { loading.value = false }
}

function onSelect(sel: WatchlistItem[]) { selectedCodes.value = sel.map(s => s.code) }

watch(searchKeyword, v => {
  if (!v || v.length < 1) { searchResults.value = []; return }
  clearTimeout((watch as any)._t)
  ;(watch as any)._t = setTimeout(async () => {
    try { searchResults.value = await searchStock(v) } catch { searchResults.value = [] }
  }, 300)
})

async function handleSearch() {
  if (!searchKeyword.value) return
  try { searchResults.value = await searchStock(searchKeyword.value) } catch { searchResults.value = [] }
}

async function addStock(item: { code: string; name: string }) {
  try { await addWatchlist(item.code); ElMessage.success(`已添加 ${item.name}`); searchResults.value = []; searchKeyword.value = ''; await loadData() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '添加失败') }
}

async function handleAdd() {
  const code = addCode.value.trim()
  if (!/^\d{6}$/.test(code)) { ElMessage.warning('请输入6位数字代码'); return }
  adding.value = true
  try { await addWatchlist(code); ElMessage.success('已添加'); showAddDialog.value = false; addCode.value = ''; await loadData() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '添加失败') } finally { adding.value = false }
}

async function removeOne(code: string) {
  try { await ElMessageBox.confirm('确定移除？', '提示', { type: 'warning' }); await removeWatchlist(code); ElMessage.success('已移除'); await loadData() } catch {}
}

async function handleBatchRemove() {
  try { await ElMessageBox.confirm(`删除${selectedCodes.value.length}只？`, '提示', { type: 'warning' }); await removeBatchWatchlist(selectedCodes.value); ElMessage.success('已删除'); selectedCodes.value = []; await loadData() } catch {}
}

async function moveRow(idx: number, dir: 'up' | 'down') {
  try { await moveWatchlist(data.value[idx].code, dir); await loadData() } catch { ElMessage.error('移动失败') }
}

// 备注编辑功能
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
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  } finally {
    savingRemark.value = false
  }
}

onMounted(loadData)
</script>

<style lang="scss" scoped>
.watchlist-table { position: relative; }
.table-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.toolbar-left { display: flex; align-items: center; gap: 6px; }
.search-dropdown { position: absolute; top: 40px; left: 0; z-index: 999; width: 280px; max-height: 260px; overflow-y: auto; background: #fff; border: 1px solid #e4e7ed; border-radius: 4px; box-shadow: 0 2px 12px rgba(0,0,0,.1); }
.search-item { display: flex; align-items: center; padding: 6px 10px; cursor: pointer; &:hover { background: #ecf5ff; } }
.s-code { font-family: monospace; width: 65px; color: #409eff; }
.s-name { flex: 1; font-size: 13px; }
.row-move { display: flex; flex-direction: column; gap: 1px; }
.up { color: #f56c6c; font-weight: 600; }
.down { color: #67c23a; font-weight: 600; }

.remark-cell {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background 0.2s;

  &:hover {
    background: #f5f7fa;

    .remark-edit-icon {
      opacity: 1;
    }
  }
}

.remark-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.remark-placeholder {
  flex: 1;
  color: #c0c4cc;
  font-size: 13px;
}

.remark-edit-icon {
  opacity: 0;
  margin-left: 8px;
  color: #909399;
  transition: opacity 0.2s;
}
</style>
