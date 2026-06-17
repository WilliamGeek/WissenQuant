import apiClient from './index'

export interface ConverterPlatform {
  value: string
  label: string
  description: string
  framework?: string
  code_format?: string
}

export interface ConvertRequest {
  source_code: string
  source_platform: string
  target_platform: string
}

export interface ConvertResponse {
  code: string
  source_platform: string
  target_platform: string
}

/** 获取支持的平台列表（从后端） */
export function getConverterPlatforms(): Promise<ConverterPlatform[]> {
  return apiClient.get('/converter/platforms')
}

/** 转换策略代码 */
export function convertStrategy(params: ConvertRequest): Promise<ConvertResponse> {
  return apiClient.post('/converter/convert', params, { timeout: 200000 })
}
