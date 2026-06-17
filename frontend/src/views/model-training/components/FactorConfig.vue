<template>
  <div class="factor-config">
    <h4 class="section-title">因子选择</h4>
    <LoadingSpinner v-if="loading" :size="16" text="加载因子..." />
    <el-checkbox-group v-else v-model="selected" class="factor-list">
      <el-checkbox v-for="f in factors" :key="f" :label="f" border size="small">{{ f }}</el-checkbox>
    </el-checkbox-group>
    <el-empty v-if="!loading && !factors.length" description="暂无可用因子" :image-size="40" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFactorList } from '@/api/model'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const factors = ref<string[]>([])
const selected = ref<string[]>([])
const loading = ref(false)

onMounted(async () => {
  loading.value = true
  try {
    factors.value = await getFactorList()
  } catch { factors.value = [] }
  finally { loading.value = false }
})
</script>

<style lang="scss" scoped>
.factor-config { margin-top: 16px; }
.section-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 10px 0; }
.factor-list { display: flex; flex-wrap: wrap; gap: 6px; }
</style>