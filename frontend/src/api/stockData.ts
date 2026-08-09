import apiClient from './index'


export interface KlineData {
  date: string
  open: number
  close: number
  high: number
  low: number
  volume: number
}

export interface RealtimeQuote {
  code: string
  name: string
  price: number
  change: number
  change_pct: number
  volume: number
  turnover: number
  pe: number
  pb: number
  market_cap: number
}

export interface MinuteData {
  time: string
  price: number
  avg_price: number
  volume: number
}

export interface AuctionData {
  code: string
  date: string
  price: number
  volume: number
  amount: number
  has_auction: boolean
}

/** 获取K线数据 */
export function getKline(code: string, days?: number, adjust?: string, period?: string): Promise<KlineData[]> {
  return apiClient.get(`/stock/${code}/kline`, { params: { days, adjust, period } })
}

/** 获取实时行情 */
export function getRealtimeQuote(code: string): Promise<RealtimeQuote> {
  return apiClient.get(`/stock/${code}/quote`).then((res: any) => res.data || res)
}

/** 获取分时数据 */
export function getMinutes(code: string): Promise<MinuteData[]> {
  return apiClient.get(`/stock/${code}/minutes`)
}

/** 获取历史分时数据 */
export function getHistoryMinutes(code: string, date: string): Promise<MinuteData[]> {
  return apiClient.get(`/stock/${code}/history-minutes`, { params: { date } })
}

/** 获取集合竞价数据 */
export function getAuction(code: string): Promise<AuctionData> {
  return apiClient.get(`/stock/${code}/auction`)
}

/** 搜索股票 */
export function searchStock(keyword: string): Promise<Array<{ code: string; name: string }>> {
  return apiClient.get('/stock/search', { params: { keyword } })
}

/** 获取北向资金流向 */
export function getNorthboundFlow(days?: number): Promise<Array<{ date: string; net_flow: number }>> {
  return apiClient.get('/stock/northbound', { params: { days } })
}

// 筹码分布数据
export interface ChipDistributionData {
  price_levels: Array<{ price: number; ratio: number }>
  avg_cost: number
  concentration: number
  profit_ratio: number
  current_price: number
  min_price: number
  max_price: number
}

/** 获取筹码分布数据 */
export function getChipDistribution(code: string, days?: number, adjust?: string, end_date?: string): Promise<{ code: number; msg: string; data: ChipDistributionData | null }> {
  return apiClient.get(`/stock/${code}/chip-distribution`, { params: { days, adjust, end_date } })
}