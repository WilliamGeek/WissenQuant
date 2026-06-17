import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { KlineData, RealtimeQuote } from '@/types/stock'
import { getKline, getRealtimeQuote } from '@/api/stockData'

export type AdjustType = 'none' | 'qfq' | 'hfq'
export type ChartMode = 'stock' | 'index'

export const ADJUST_OPTIONS: { value: AdjustType; label: string; desc: string }[] = [
  { value: 'none', label: '不复权', desc: '原始交易价格，保持历史真实成交价' },
  { value: 'qfq', label: '前复权', desc: '以最新价为基准向前折算，适合技术分析' },
  { value: 'hfq', label: '后复权', desc: '以首发价为基准向后推算，适合观察累计收益' },
]

export const useChartStore = defineStore('chart', () => {
  const klineData = ref<KlineData[]>([])
  const quote = ref<RealtimeQuote | null>(null)
  const loading = ref(false)
  const activeIndicators = ref<string[]>(['ma'])
  const adjustType = ref<AdjustType>('qfq')
  const currentCode = ref('')
  const currentName = ref('')
  const mode = ref<ChartMode>('stock')

  async function loadKline(code: string, days = 365, adjust?: AdjustType) {
    mode.value = 'stock'
    currentCode.value = code
    currentName.value = ''
    if (adjust !== undefined) adjustType.value = adjust
    loading.value = true
    try {
      const result = await getKline(code, days, adjustType.value)
      const data = Array.isArray(result) ? result : []
      klineData.value = [...data]
    } catch (err) {
      console.error('loadKline ERROR:', err)
      klineData.value = []
    } finally {
      loading.value = false
    }
  }

  async function loadIndexKline(code: string, name: string, days = 365) {
    mode.value = 'index'
    currentCode.value = code
    currentName.value = name
    adjustType.value = 'none'
    loading.value = true
    try {
      const result = await getKline(code, days, 'none')
      const data = Array.isArray(result) ? result : []
      klineData.value = [...data]
    } catch (err) {
      console.error('loadIndexKline ERROR:', err)
      klineData.value = []
    } finally {
      loading.value = false
    }
  }

  async function reloadKline(days?: number) {
    if (!currentCode.value) return
    loading.value = true
    try {
      klineData.value = [...(await getKline(currentCode.value, days ?? 365, adjustType.value))]
    } finally {
      loading.value = false
    }
  }

  async function setAdjustType(adjust: AdjustType, days?: number) {
    adjustType.value = adjust
    if (!currentCode.value) return
    loading.value = true
    try {
      const data = await getKline(currentCode.value, days ?? 365, adjust)
      if (data && data.length > 0) {
        klineData.value = [...data]
      } else {
        klineData.value = []
      }
    } catch (err) {
      console.error('setAdjustType - 请求失败:', err)
      klineData.value = []
    } finally {
      loading.value = false
    }
  }

  async function loadQuote(code: string) {
    try {
      quote.value = await getRealtimeQuote(code)
    } catch {
      quote.value = null
    }
  }

  function toggleIndicator(indicator: string) {
    const idx = activeIndicators.value.indexOf(indicator)
    if (idx >= 0) {
      activeIndicators.value.splice(idx, 1)
    } else {
      activeIndicators.value.push(indicator)
    }
  }

  return {
    klineData, quote, loading, activeIndicators, adjustType, currentCode, currentName, mode,
    loadKline, loadIndexKline, reloadKline, setAdjustType, loadQuote, toggleIndicator,
  }
})
