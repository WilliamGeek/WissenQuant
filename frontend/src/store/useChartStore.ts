import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { KlineData, RealtimeQuote } from '@/types/stock'
import type { MinuteData, AuctionData } from '@/api/stockData'
import { getKline, getRealtimeQuote, getMinutes, getHistoryMinutes, getAuction } from '@/api/stockData'

export type AdjustType = 'none' | 'qfq' | 'hfq'
export type ChartMode = 'stock' | 'index'
export type ChartType = 'minute' | '5day' | 'daily' | 'weekly' | 'monthly'

export const CHART_TYPE_OPTIONS: { value: ChartType; label: string }[] = [
  { value: 'minute', label: '分时' },
  { value: '5day', label: '5日' },
  { value: 'daily', label: '日K' },
  { value: 'weekly', label: '周K' },
  { value: 'monthly', label: '月K' },
]

export const ADJUST_OPTIONS: { value: AdjustType; label: string; desc: string }[] = [
  { value: 'none', label: '不复权', desc: '原始交易价格，保持历史真实成交价' },
  { value: 'qfq', label: '前复权', desc: '以最新价为基准向前折算，适合技术分析' },
  { value: 'hfq', label: '后复权', desc: '以首发价为基准向后推算，适合观察累计收益' },
]

// 图表类型到后端 period 参数的映射
function chartTypeToPeriod(chartType: ChartType): string {
  const map: Record<ChartType, string> = {
    minute: 'daily',
    '5day': 'daily',
    daily: 'daily',
    weekly: 'weekly',
    monthly: 'monthly',
  }
  return map[chartType]
}

// 图表类型到天数/数量的映射
// 注意：对于月K，eltdx 的 count 参数表示K线根数而非天数
function chartTypeToDays(chartType: ChartType): number {
  const map: Record<ChartType, number> = {
    minute: 1,
    '5day': 5,
    daily: 365,
    weekly: 260,      // ~5年周K
    monthly: 120,     // ~10年月K（eltdx count=K线根数）
  }
  return map[chartType]
}

export const useChartStore = defineStore('chart', () => {
  const klineData = ref<KlineData[]>([])
  const minuteData = ref<MinuteData[]>([])
  const auctionData = ref<AuctionData | null>(null)
  const quote = ref<RealtimeQuote | null>(null)
  const loading = ref(false)
  const activeIndicators = ref<string[]>(['ma'])
  const adjustType = ref<AdjustType>('qfq')
  const chartType = ref<ChartType>('daily')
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
      const period = chartTypeToPeriod(chartType.value)
      const result = await getKline(code, days, adjustType.value, period)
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
      const result = await getKline(code, days, 'none', 'daily')
      const data = Array.isArray(result) ? result : []
      klineData.value = [...data]
    } catch (err) {
      console.error('loadIndexKline ERROR:', err)
      klineData.value = []
    } finally {
      loading.value = false
    }
  }

  async function loadMinutes(code: string) {
    mode.value = 'stock'
    currentCode.value = code
    currentName.value = ''
    loading.value = true
    try {
      const result = await getMinutes(code)
      minuteData.value = Array.isArray(result) ? result : []
    } catch (err) {
      console.error('loadMinutes ERROR:', err)
      minuteData.value = []
    } finally {
      loading.value = false
    }
  }

  async function load5DayMinutes(code: string) {
    mode.value = 'stock'
    currentCode.value = code
    currentName.value = ''
    loading.value = true
    try {
      // 获取近5个交易日的分时数据，拼接在一起
      const allData: MinuteData[] = []
      const today = new Date()
      let daysBack = 0
      let tradingDaysFound = 0

      // 收集所有日期的数据（从旧到新）
      const dayDataMap: Map<string, MinuteData[]> = new Map()

      // 从最近一个工作日往回找5个交易日
      while (tradingDaysFound < 5 && daysBack < 15) {
        const d = new Date(today)
        d.setDate(d.getDate() - daysBack)
        // 跳过周末
        if (d.getDay() === 0 || d.getDay() === 6) {
          daysBack++
          continue
        }
        const dateStr = d.toISOString().split('T')[0]
        try {
          // 当天使用 getMinutes（当日分时API），过去日期使用 getHistoryMinutes
          let result: MinuteData[]
          if (daysBack === 0) {
            console.log(`[load5DayMinutes] 获取当天分时数据: ${code}`)
            result = await getMinutes(code)
          } else {
            console.log(`[load5DayMinutes] 获取历史分时数据: ${code} ${dateStr}`)
            result = await getHistoryMinutes(code, dateStr)
          }
          console.log(`[load5DayMinutes] ${dateStr} 返回 ${result?.length || 0} 条数据`)
          if (Array.isArray(result) && result.length > 0) {
            // 过滤掉无效数据（价格为 null/0/undefined）
            const validData = result.filter((pt: MinuteData) =>
              pt.price != null && pt.price > 0
            )
            if (validData.length > 0) {
              dayDataMap.set(dateStr, validData)
              tradingDaysFound++
            }
          }
        } catch (err) {
          // 该日无数据（可能非交易日），跳过
          console.warn(`[load5DayMinutes] ${dateStr} 获取失败:`, err)
        }
        daysBack++
      }

      // 按日期从旧到新排序，然后拼接
      const sortedDates = Array.from(dayDataMap.keys()).sort()
      sortedDates.forEach((dateStr) => {
        const dayData = dayDataMap.get(dateStr)!
        const dayLabel = `${dateStr.slice(5)}` // MM-DD
        // 确保日内数据按时间正序排列
        const sortedDayData = [...dayData].sort((a, b) => {
          // 提取时间部分比较（HH:MM 格式）
          const timeA = a.time || ''
          const timeB = b.time || ''
          return timeA.localeCompare(timeB)
        })

        // 计算日内 VWAP（成交量加权平均价），作为均价
        let cumPV = 0 // 累计 价格×成交量
        let cumVol = 0 // 累计成交量
        sortedDayData.forEach((pt) => {
          const price = pt.price || 0
          const vol = pt.volume || 0
          cumPV += price * vol
          cumVol += vol
          const avgPrice = cumVol > 0 ? cumPV / cumVol : price
          allData.push({ ...pt, time: `${dayLabel} ${pt.time}`, avg_price: avgPrice })
        })
      })

      minuteData.value = allData
      loading.value = false
      console.log(`[load5DayMinutes] 共获取 ${tradingDaysFound} 个交易日, 总计 ${allData.length} 条数据`)
    } catch (err) {
      console.error('load5DayMinutes ERROR:', err)
      minuteData.value = []
      loading.value = false
    }
  }

  async function loadAuction(code: string) {
    try {
      const result = await getAuction(code)
      auctionData.value = result || null
    } catch {
      auctionData.value = null
    }
  }

  async function reloadKline(days?: number) {
    if (!currentCode.value) return
    loading.value = true
    try {
      const period = chartTypeToPeriod(chartType.value)
      klineData.value = [...(await getKline(currentCode.value, days ?? chartTypeToDays(chartType.value), adjustType.value, period))]
    } finally {
      loading.value = false
    }
  }

  async function setChartType(type: ChartType) {
    chartType.value = type
    if (!currentCode.value) return
    if (type === 'minute') {
      await loadMinutes(currentCode.value)
      await loadAuction(currentCode.value)
    } else if (type === '5day') {
      await load5DayMinutes(currentCode.value)
      await loadAuction(currentCode.value)
    } else {
      await loadKline(currentCode.value, chartTypeToDays(type))
    }
  }

  async function setAdjustType(adjust: AdjustType, days?: number) {
    adjustType.value = adjust
    if (!currentCode.value) return
    loading.value = true
    try {
      const period = chartTypeToPeriod(chartType.value)
      const data = await getKline(currentCode.value, days ?? chartTypeToDays(chartType.value), adjust, period)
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
    klineData, minuteData, auctionData, quote, loading, activeIndicators, adjustType, chartType, currentCode, currentName, mode,
    loadKline, loadIndexKline, loadMinutes, load5DayMinutes, loadAuction, reloadKline, setChartType, setAdjustType, loadQuote, toggleIndicator,
  }
})
