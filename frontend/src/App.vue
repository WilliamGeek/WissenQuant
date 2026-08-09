<template>
  <div id="wissenquant-app">
    <!-- 登录页独立显示 -->
    <router-view v-if="isLoginPage" v-slot="{ Component }">
      <transition name="fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>

    <!-- 主布局（侧边栏 + 头部 + 内容） -->
    <el-container v-else class="app-container">
      <el-aside width="64px" class="app-sidebar-wrapper">
        <AppSidebar />
      </el-aside>
      <el-container>
        <el-header height="56px" class="app-header-wrapper">
          <AppHeader />
        </el-header>
        <el-main class="app-main">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <KeepAlive :include="cachedViews">
                <component :is="Component" />
              </KeepAlive>
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppHeader from '@/components/common/AppHeader.vue'
import AppSidebar from '@/components/common/AppSidebar.vue'

const route = useRoute()
const isLoginPage = computed(() => route.path === '/login')

/** 需要缓存的组件名称列表（与 defineOptions name 保持一致） */
const cachedViews = [
  'Dashboard',
  'StrategyGenerator',
  'ChartAnalysis',
  'Backtest',
  'ModelTraining',
  'ModelRepo',
  'KronosPrediction',
]
</script>

<style lang="scss">
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app, #wissenquant-app {
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.app-container {
  height: 100%;
}

.app-sidebar-wrapper {
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
  border-right: 1px solid #2a2a4a;
}

.app-header-wrapper {
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 24px;
}

.app-main {
  background: #f5f7fa;
  padding: 12px 16px;
  overflow-y: auto;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
