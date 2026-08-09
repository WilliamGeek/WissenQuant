import apiClient from './index'
import type {
  KronosPredictRequest,
  KronosPredictResponse,
  KronosHealthResponse,
  KronosModelInfo,
  KronosModelSwitchRequest,
  KronosModelSwitchResponse,
} from '@/types/kronos'

/** 获取 Kronos 服务健康状态 */
export function getKronosHealth(): Promise<KronosHealthResponse> {
  return apiClient.get('/kronos/health')
}

/** 获取可用模型信息 */
export function getKronosModelInfo(): Promise<KronosModelInfo> {
  return apiClient.get('/kronos/models/info')
}

/** 切换模型 */
export function switchKronosModel(
  data: KronosModelSwitchRequest
): Promise<KronosModelSwitchResponse> {
  return apiClient.post('/kronos/models/switch', data)
}

/** 执行K线预测 (手动输入数据) */
export function predictKline(
  data: KronosPredictRequest
): Promise<KronosPredictResponse> {
  return apiClient.post('/kronos/predict', data)
}

/** 批量K线预测 */
export function predictKlineBatch(
  data: KronosPredictRequest[]
): Promise<KronosPredictResponse[]> {
  return apiClient.post('/kronos/predict/batch', data)
}

/** 拉取股票K线数据 (含amount成交额) */
export function getKronosKline(
  code: string,
  days: number = 365,
  adjust: string = 'none',
  config?: { timeout?: number }
): Promise<Array<{
  date: string; open: number; close: number; high: number;
  low: number; volume: number; amount: number;
}>> {
  return apiClient.get(`/kronos/kline/${code}`, {
    params: { days, adjust },
    timeout: config?.timeout ?? 60000,  // 默认60s超时
  })
}

/** 一键预测：拉取真实股票K线 → Kronos预测 */
export function predictStock(
  code: string,
  params: {
    days?: number
    pred_len?: number
    T?: number
    top_p?: number
    sample_count?: number
    freq?: string
    adjust?: string
  } = {}
): Promise<KronosPredictResponse> {
  return apiClient.post(`/kronos/predict/stock/${code}`, null, { params })
}