import { defineStore } from 'pinia'
import { ref } from 'vue'
import { runBacktest, fetchStockData, type BacktestConfig, type BacktestResult } from '@/api/backtest'

export const useBacktestStore = defineStore('backtest', () => {
  const result = ref<BacktestResult | null>(null)
  const loading = ref(false)
  const stockDataInfo = ref<{ name: string; count: number } | null>(null)

  /** 拉取股票数据（预加载） */
  async function fetchStockData(params: {
    stock_code: string
    start_date: string
    end_date: string
    adjust?: string
  }) {
    try {
      const info = await fetchStockData(params)
      stockDataInfo.value = info
      return info
    } catch (e) {
      stockDataInfo.value = null
      throw e
    }
  }

  /** 执行回测 */
  async function execute(config: BacktestConfig) {
    loading.value = true
    try {
      result.value = await runBacktest(config)
      return result.value
    } finally {
      loading.value = false
    }
  }

  return { result, loading, stockDataInfo, execute, fetchStockData }
})
