export interface Strategy {
  id: string
  name: string
  description: string
  code: string
  platform: string
  created_at: string
  updated_at: string
}

export interface GenerateStrategyRequest {
  description: string
  platform?: 'python' | 'javascript'
  style?: 'trend' | 'mean_reversion' | 'momentum' | 'ml'
}