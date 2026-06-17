import apiClient from './index'

export interface BacktestConfig {
  stock_code: string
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

/** 拉取股票数据（用于预览/预加载） */
export function fetchStockData(params: {
  stock_code: string
  start_date: string
  end_date: string
  adjust?: string
}): Promise<{ name: string; count: number }> {
  return apiClient.get('/backtest/fetch-data', { params })
}

/** 执行回测 */
export function runBacktest(config: BacktestConfig): Promise<BacktestResult> {
  return apiClient.post('/backtest/run', config)
}

/** 获取回测结果 */
export function getBacktestResult(id: string): Promise<BacktestResult> {
  return apiClient.get(`/backtest/result/${id}`)
}
