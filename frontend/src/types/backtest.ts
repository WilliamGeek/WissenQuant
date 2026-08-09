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
  cost?: number
  profit?: number
  // 操作明细字段
  stock_code?: string
  stock_name?: string
  trans_amount?: number
  trans_count?: number
  trans_price?: number
  trans_date?: string
  buy_sell?: number  // 1=买入, 2=卖出
  market?: number    // 1=深圳, 2=上海
  op?: number        // 1=开仓, 2=平仓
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