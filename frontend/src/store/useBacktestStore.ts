import { defineStore } from 'pinia'
import { ref } from 'vue'
import { runBacktest, pollBacktestResult, fetchStockData, type BacktestConfig, type BacktestResult } from '@/api/backtest'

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

  /** 执行回测（异步提交 + 轮询） */
  async function execute(config: BacktestConfig, onProgress?: (msg: string) => void) {
    loading.value = true
    try {
      // 提交任务
      const { task_id } = await runBacktest(config)
      onProgress?.('回测任务已提交，等待执行...')

      // 轮询结果（最多300秒，每2秒一次）
      const maxPolls = 150
      const pollInterval = 2000

      for (let i = 0; i < maxPolls; i++) {
        await new Promise(resolve => setTimeout(resolve, pollInterval))

        const response = await pollBacktestResult(task_id)

        if (response.status === 'completed') {
          result.value = response.result!
          onProgress?.('回测完成！')
          return result.value
        } else if (response.status === 'failed') {
          throw new Error(response.error || '回测执行失败')
        }
        // pending/running: 更新进度
        if (i % 5 === 0) {
          onProgress?.(`回测执行中... (${Math.round(i / maxPolls * 100)}%)`)
        }
      }

      throw new Error('回测超时（300秒），请检查后端日志')
    } finally {
      loading.value = false
    }
  }

  return { result, loading, stockDataInfo, execute, fetchStockData }
})
