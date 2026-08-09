export type ModelType =
  | 'lightgbm' | 'xgboost' | 'catboost' | 'linear' | 'doubleensemble'
  | 'mlp' | 'lstm' | 'gru' | 'transformer' | 'tcn'
  | 'tcts' | 'hist' | 'igmtf' | 'krnn' | 'sandwich' | 'add' | 'adarnn'

export interface ModelConfig {
  model_type: ModelType
  train_start: string
  train_end: string
  valid_start: string
  valid_end: string
  factors?: string[]
  params?: Record<string, unknown>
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

export interface FactorInfo {
  name: string
  description: string
  category: string
  formula: string
}