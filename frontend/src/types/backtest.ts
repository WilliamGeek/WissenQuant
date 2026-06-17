export interface BacktestConfig {
  stock_code: string
  start_date: string
  end_date: string
  strategy_code?: string
  model_type?: string
  initial_capital?: number
}

export interface TradeRecord {
  date: string
  type: 'buy' | 'sell'
  price: number
  volume: number
  profit?: number
}

export interface PerformanceMetrics {
  total_return: number
  annual_return: number
  sharpe_ratio: number
  max_drawdown: number
  win_rate: number
  total_trades: number
}

export interface BacktestResult {
  equity_curve: Array<{ date: string; value: number }>
  drawdown_curve: Array<{ date: string; value: number }>
  monthly_returns: Array<{ month: string; return_pct: number }>
  trades: TradeRecord[]
  metrics: PerformanceMetrics
}