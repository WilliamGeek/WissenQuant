import apiClient from './index'

export interface WatchlistItem {
  code: string
  name: string
  sort_order: number
  remark: string
  alert_price: Record<string, number>
  created_at: string
  updated_at: string
  // 行情字段（附加）
  price?: number
  change_pct?: number
  change?: number
  volume?: number
  turnover?: number
  pe?: number
  pb?: number
  market_cap?: number
}

export interface WatchlistResponse {
  code: number
  msg: string
  data: WatchlistItem[]
}

/** 获取自选股列表 */
export function getWatchlist(): Promise<WatchlistResponse> {
  return apiClient.get('/watchlist/list')
}

/** 添加自选股 */
export function addWatchlist(code: string, remark = '', alertPrice: Record<string, number> = {}): Promise<any> {
  return apiClient.post('/watchlist/add', { code, remark, alert_price: alertPrice })
}

/** 批量添加自选股 */
export function addBatchWatchlist(codes: string[]): Promise<any> {
  return apiClient.post('/watchlist/add-batch', null, { params: { codes: codes.join(',') } })
}

/** 移除自选股 */
export function removeWatchlist(code: string): Promise<any> {
  return apiClient.delete(`/watchlist/remove/${code}`)
}

/** 批量移除 */
export function removeBatchWatchlist(codes: string[]): Promise<any> {
  return apiClient.post('/watchlist/remove-batch', null, { params: { codes: codes.join(',') } })
}

/** 更新自选股 */
export function updateWatchlist(code: string, data: { remark?: string; alert_price?: Record<string, number> }): Promise<any> {
  return apiClient.put(`/watchlist/update/${code}`, data)
}

/** 批量重排 */
export function reorderWatchlist(orders: Array<{ code: string; sort_order: number }>): Promise<any> {
  return apiClient.post('/watchlist/reorder', { orders })
}

/** 上移/下移 */
export function moveWatchlist(code: string, direction: 'up' | 'down'): Promise<any> {
  return apiClient.post(`/watchlist/move/${code}/${direction}`)
}

/** 搜索股票 */
export function searchStock(keyword: string): Promise<{ code: string; name: string }[]> {
  return apiClient.get('/stock/search', { params: { keyword } })
}
