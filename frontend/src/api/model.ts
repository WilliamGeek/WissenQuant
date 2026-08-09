import apiClient from './index'

export interface ModelConfig {
  model_type: string
  train_start: string
  train_end: string
  valid_start: string
  valid_end: string
  factors?: string[]
  params?: Record<string, number | string>
}

export interface TrainingStatus {
  id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  metrics?: Record<string, number>
  error?: string
}

export interface ModelEvaluation {
  ic: number
  icir: number
  rank_ic: number
  annual_return: number
  sharpe_ratio: number
  max_drawdown: number
}

/** 启动模型训练 */
export function startTraining(config: ModelConfig): Promise<{ id: string }> {
  return apiClient.post('/model/train', config)
}

/** 获取训练状态 */
export function getTrainingStatus(id: string): Promise<TrainingStatus> {
  return apiClient.get(`/model/status/${id}`)
}

/** 获取模型评估结果 */
export function evaluateModel(id: string): Promise<ModelEvaluation> {
  return apiClient.get(`/model/evaluate/${id}`)
}

/** 获取因子列表（完整信息） */
export interface FactorInfo {
  name: string
  description: string
  category: string
  formula: string
}

export function getFactorList(): Promise<FactorInfo[]> {
  return apiClient.get('/factor/list').then((res: any) => res.factors || [])
}

/** 获取因子名称列表（仅名称，用于下拉选择） */
export function getFactorNames(): Promise<string[]> {
  return apiClient.get('/factor/list/names').then((res: any) => res.names || [])
}