import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  getKronosHealth,
  predictKline,
  predictKlineBatch,
  getKronosKline,
  predictStock,
  getKronosModelInfo,
  switchKronosModel,
} from '@/api/kronos'
import type {
  KronosPredictRequest,
  KronosPredictResponse,
  KronosHealthResponse,
  KronosModelInfo,
  KlineDataPoint,
  PredictionRecord,
} from '@/types/kronos'

export const useKronosStore = defineStore('kronos', () => {
  // Health
  const health = ref<KronosHealthResponse | null>(null)
  const serviceReady = ref(false)

  // Model
  const modelInfo = ref<KronosModelInfo | null>(null)
  const switchingModel = ref(false)
  const modelSwitchError = ref<string | null>(null)

  // Prediction
  const predictionResult = ref<KronosPredictResponse | null>(null)
  const predictions = ref<PredictionRecord[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Input state
  const klines = ref<KlineDataPoint[]>([])
  const predLen = ref(30)
  const temperature = ref(1.0)
  const topP = ref(0.9)
  const sampleCount = ref(1)
  const freq = ref('D')

  // Stock code state
  const stockCode = ref('')
  const stockName = ref('')
  const stockDays = ref(365)
  const fetchingKline = ref(false)
  const historicalDates = ref<string[]>([])
  const adjust = ref<'none' | 'qfq' | 'hfq'>('none')

  /** 检查服务状态 */
  async function checkHealth() {
    try {
      health.value = await getKronosHealth()
      serviceReady.value = health.value.status === 'ready'
    } catch {
      serviceReady.value = false
      health.value = null
    }
  }

  /** 获取模型信息 */
  async function fetchModelInfo() {
    try {
      modelInfo.value = await getKronosModelInfo()
    } catch {
      modelInfo.value = null
    }
  }

  /** 切换模型 */
  async function switchModel(modelKey: 'small' | 'base') {
    switchingModel.value = true
    modelSwitchError.value = null
    try {
      const result = await switchKronosModel({ model_key: modelKey })
      if (result.success) {
        modelInfo.value = await getKronosModelInfo()
        await checkHealth()
      } else {
        modelSwitchError.value = result.error || '模型切换失败'
      }
    } catch (e: any) {
      modelSwitchError.value = e?.response?.data?.detail || '模型切换失败'
    } finally {
      switchingModel.value = false
    }
  }

  /** 从 a-stock-data 拉取指定股票的K线数据 */
  async function fetchStockKline(code: string, days: number = 365) {
    fetchingKline.value = true
    error.value = null
    try {
      const data = await getKronosKline(code, days, adjust.value)
      if (!data || data.length < 10) {
        error.value = `股票 ${code} 数据不足 (仅${data?.length || 0}条)`
        return false
      }
      klines.value = data.map(k => ({
        open: k.open,
        high: k.high,
        low: k.low,
        close: k.close,
        volume: k.volume,
        amount: k.amount || k.volume * k.close,
      }))
      historicalDates.value = data.map(k => k.date)
      stockCode.value = code
      stockDays.value = days
      return true
    } catch (e: any) {
      error.value = e?.response?.data?.detail || `拉取 ${code} K线数据失败`
      return false
    } finally {
      fetchingKline.value = false
    }
  }

  /** 一键预测：拉取股票K线 + Kronos推理 */
  async function predictStockCode(code: string) {
    loading.value = true
    error.value = null
    try {
      const result = await predictStock(code, {
        days: stockDays.value,
        pred_len: predLen.value,
        T: temperature.value,
        top_p: topP.value,
        sample_count: sampleCount.value,
        freq: freq.value === 'D' ? 'daily' : freq.value === 'W' ? 'weekly' : 'monthly',
        adjust: adjust.value,
      })
      predictionResult.value = result
      if (result.success && result.predictions) {
        predictions.value = result.predictions
      } else {
        error.value = result.error || '预测失败'
      }
      stockCode.value = code
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e?.message || '预测请求失败'
    } finally {
      loading.value = false
    }
  }

  /** 执行预测 */
  async function runPrediction() {
    if (klines.value.length < 10) {
      error.value = '至少需要10条K线数据'
      return
    }

    loading.value = true
    error.value = null

    try {
      const req: KronosPredictRequest = {
        klines: klines.value,
        pred_len: predLen.value,
        T: temperature.value,
        top_p: topP.value,
        sample_count: sampleCount.value,
        freq: freq.value,
      }

      predictionResult.value = await predictKline(req)

      if (predictionResult.value.success && predictionResult.value.predictions) {
        predictions.value = predictionResult.value.predictions
      } else {
        error.value = predictionResult.value.error || '预测失败'
      }
    } catch (e: any) {
      error.value = e?.response?.data?.detail || e?.message || '预测请求失败'
    } finally {
      loading.value = false
    }
  }

  /** 设置K线数据 */
  function setKlines(data: KlineDataPoint[]) {
    klines.value = data
  }

  /** 重置结果 */
  function resetResult() {
    predictionResult.value = null
    predictions.value = []
    error.value = null
  }

  return {
    health,
    serviceReady,
    modelInfo,
    switchingModel,
    modelSwitchError,
    predictionResult,
    predictions,
    loading,
    error,
    klines,
    predLen,
    temperature,
    topP,
    sampleCount,
    freq,
    stockCode,
    stockName,
    stockDays,
    fetchingKline,
    historicalDates,
    adjust,
    checkHealth,
    fetchModelInfo,
    switchModel,
    runPrediction,
    fetchStockKline,
    predictStockCode,
    setKlines,
    resetResult,
  }
})