/** Kronos K线序列预测 相关类型定义 */

/** 单条K线数据点 */
export interface KlineDataPoint {
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount: number
}

/** 预测请求参数 */
export interface KronosPredictRequest {
  klines: KlineDataPoint[]
  pred_len: number
  T: number
  top_p: number
  sample_count: number
  freq: string
}

/** 单条预测结果 */
export interface PredictionRecord {
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount: number
}

/** 预测响应 */
export interface KronosPredictResponse {
  success: boolean
  predictions?: PredictionRecord[]
  lookback: number
  pred_len: number
  inference_time_ms: number
  vram_used_mb?: number
  error?: string
}

/** 健康检查响应 */
export interface KronosHealthResponse {
  status: string
  model: string
  device: string
  vram_used_mb?: number
  vram_total_mb?: number
}

/** 模型信息 */
export interface KronosModelInfo {
  available_models: Record<string, string>
  current_model: string | null
  loading: boolean
}

/** 模型切换请求 */
export interface KronosModelSwitchRequest {
  model_key: 'small' | 'base'
}

/** 模型切换响应 */
export interface KronosModelSwitchResponse {
  success: boolean
  model: string
  error?: string
}