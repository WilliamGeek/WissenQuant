import apiClient from './index'

export type BacktestMode = 'single' | 'all_a'

export interface BacktestConfig {
  stock_code?: string
  backtest_mode?: BacktestMode
  start_date: string
  end_date: string
  strategy_code?: string
  model_type?: string
  model_id?: string
  initial_capital?: number
  adjust?: string  // 复权方式: qfq / hfq / none
  slippage?: number
  commission_rate?: number
  commission_min?: number
  stamp_duty_rate?: number
  top_n?: number
  rebalance_days?: number
}

export interface BacktestResult {
  equity_curve: Array<{ date: string; value: number }>
  drawdown_curve: Array<{ date: string; value: number }>
  trades: Array<{
    date: string
    type: 'buy' | 'sell'
    price: number
    volume: number
    profit?: number
    cost?: number
  }>
  metrics: {
    total_return: number
    annual_return: number
    sharpe_ratio: number
    max_drawdown: number
    win_rate: number
    total_trades: number
    alpha?: number
    beta?: number
    calmar_ratio?: number
    max_drawdown_duration?: number
    benchmark_return?: number
  }
  kline_data?: Array<{
    date: string
    open: number
    high: number
    low: number
    close: number
  }>
  error?: string
}

/** 拉取单股数据（用于预览/预加载） */
export function fetchStockData(params: {
  stock_code: string
  start_date: string
  end_date: string
  adjust?: string
}): Promise<{ name: string; count: number }> {
  return apiClient.get('/backtest/fetch-data', { params })
}

/** 拉取全A股列表（用于全A选股回测模式） */
export function fetchAllAData(params: {
  start_date: string
  end_date: string
}): Promise<{ stock_count: number; sample: Array<{ code: string; name: string }> }> {
  return apiClient.get('/backtest/fetch-all-a', { params })
}

/** 执行回测（异步提交） */
export function runBacktest(config: BacktestConfig): Promise<{ task_id: string; status: string }> {
  return apiClient.post('/backtest/run', config)
}

/** 轮询回测结果 */
export function pollBacktestResult(task_id: string): Promise<{
  status: string
  result?: BacktestResult
  error?: string
}> {
  return apiClient.get(`/backtest/result/${task_id}`)
}
