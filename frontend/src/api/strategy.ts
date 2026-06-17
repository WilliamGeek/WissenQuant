import apiClient from './index'

export interface GenerateStrategyParams {
  description: string
  platform?: string
  style?: string
}

export interface GenerateStrategyResult {
  code: string
  explanation: string
  platform: string
}

/** AI策略生成 */
export function generateStrategy(params: GenerateStrategyParams): Promise<GenerateStrategyResult> {
  return apiClient.post('/strategy/generate', params, { timeout: 200000 })
}

/** 获取策略历史 */
export function getStrategyHistory(): Promise<GenerateStrategyResult[]> {
  return apiClient.get('/strategy/history')
}