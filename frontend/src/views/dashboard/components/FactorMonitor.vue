<template>
  <div class="factor-monitor">
    <h4 class="section-title">因子监控</h4>
    <div class="factor-list">
      <el-tag v-for="f in factors" :key="f.name" size="small" type="info">{{ f.name }}</el-tag>
      <el-empty v-if="!factors.length" description="暂无因子数据" :image-size="40" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFactorList } from '@/api/model'

const factors = ref<Array<{ name: string; category: string }>>([])

onMounted(async () => {
  try {
    const res = await getFactorList()
    factors.value = (res as any).factors?.slice(0, 12) || []
  } catch { factors.value = [] }
})
</script>

<style lang="scss" scoped>
.factor-monitor { background: #fff; border-radius: 8px; border: 1px solid #e4e7ed; padding: 16px 20px; margin-top: 16px; }
.section-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 12px 0; }
.factor-list { display: flex; flex-wrap: wrap; gap: 6px; }
</style>