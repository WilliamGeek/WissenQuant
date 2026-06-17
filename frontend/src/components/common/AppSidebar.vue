<template>
  <nav class="app-sidebar">
    <div class="sidebar-logo">
      <span class="logo-text">WQ</span>
    </div>
    <div class="sidebar-nav">
      <router-link
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="nav-item"
        :class="{ active: isActive(item.path) }"
        :title="item.label"
      >
        <el-icon :size="22"><component :is="item.icon" /></el-icon>
      </router-link>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()

const navItems = [
  { path: '/', label: '仪表盘', icon: 'Odometer' },
  { path: '/strategy-generator', label: '策略生成与转换', icon: 'MagicStick' },
  { path: '/chart-analysis', label: '图表分析', icon: 'TrendCharts' },
  { path: '/backtest', label: '策略回测', icon: 'DataAnalysis' },
  { path: '/model-training', label: '模型训练', icon: 'Cpu' },
  { path: '/model-repo', label: '模型仓库', icon: 'FolderOpened' },
  { path: '/kronos-prediction', label: 'Kronos预测', icon: 'TrendCharts' },
]

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<style lang="scss" scoped>
.app-sidebar {
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
  padding-top: 12px;
}

.sidebar-logo {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: linear-gradient(135deg, #409eff, #67c23a);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24px;
}

.logo-text {
  color: #fff;
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -1px;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}

.nav-item {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  color: #8b8fa3;
  transition: all 0.2s ease;
  position: relative;

  &:hover {
    color: #e0e0e0;
    background: rgba(255, 255, 255, 0.08);
  }

  &.active {
    color: #409eff;
    background: rgba(64, 158, 255, 0.15);

    &::before {
      content: '';
      position: absolute;
      left: -8px;
      top: 50%;
      transform: translateY(-50%);
      width: 3px;
      height: 20px;
      background: #409eff;
      border-radius: 0 3px 3px 0;
    }
  }
}
</style>