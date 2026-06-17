import apiClient from './index'

export interface IndicatorParams {
  code: string
  indicator: string
  days?: number
  params?: Record<string, number>
}

export interface IndicatorResult {
  dates: string[]
  values: number[]
  name: string
}

/** 计算技术指标 */
export function calculateIndicator(params: IndicatorParams): Promise<IndicatorResult> {
  return apiClient.post('/indicator/calculate', params)
}

/** 获取可用指标列表 */
export function getIndicatorList(): Promise<string[]> {
  return apiClient.get('/indicator/list')
}