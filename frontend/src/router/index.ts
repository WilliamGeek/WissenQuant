import { createRouter, createWebHistory, type RouteRecordRaw, type NavigationGuardNext } from 'vue-router'
import { getToken } from '@/api/index'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { title: '登录', requiresAuth: false, keepAlive: false },
  },
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/dashboard/index.vue'),
    meta: { title: '仪表盘', icon: 'Odometer', keepAlive: true },
  },
  {
    path: '/strategy-generator',
    name: 'StrategyGenerator',
    component: () => import('@/views/strategy-generator/index.vue'),
    meta: { title: 'AI策略生成', icon: 'MagicStick', keepAlive: true },
  },
  {
    path: '/chart-analysis',
    name: 'ChartAnalysis',
    component: () => import('@/views/chart-analysis/index.vue'),
    meta: { title: '图表分析', icon: 'TrendCharts', keepAlive: true },
  },
  {
    path: '/backtest',
    name: 'Backtest',
    component: () => import('@/views/backtest/index.vue'),
    meta: { title: '策略回测', icon: 'DataAnalysis', keepAlive: true },
  },
  {
    path: '/model-training',
    name: 'ModelTraining',
    component: () => import('@/views/model-training/index.vue'),
    meta: { title: '模型训练', icon: 'Cpu', keepAlive: true },
  },
  {
    path: '/model-repo',
    name: 'ModelRepo',
    component: () => import('@/views/model-repo/index.vue'),
    meta: { title: '模型仓库', icon: 'FolderOpened', keepAlive: true },
  },
  {
    path: '/kronos-prediction',
    name: 'KronosPrediction',
    component: () => import('@/views/kronos-prediction/index.vue'),
    meta: { title: 'Kronos预测', icon: 'TrendCharts', keepAlive: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next: NavigationGuardNext) => {
  const token = getToken()
  // 登录页面不需要认证
  if (to.meta.requiresAuth === false) {
    // 如果已登录，跳转到首页
    if (token && to.path === '/login') {
      next('/')
    } else {
      next()
    }
  } else {
    // 需要认证的页面
    if (!token) {
      next('/login')
    } else {
      next()
    }
  }
})

export default router