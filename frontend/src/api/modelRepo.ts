import apiClient from './index'

export interface TrainedModel {
  training_id: string
  name: string
  model_type: string
  status: string
  config: Record<string, any>
  metrics: Record<string, number>
  stock_code: string
  created_at: string
}

/** 获取模型列表 */
export function getModelList(): Promise<TrainedModel[]> {
  return apiClient.get('/model-repo/list')
}

/** 获取模型详情 */
export function getModelDetail(trainingId: string): Promise<TrainedModel> {
  return apiClient.get(`/model-repo/${trainingId}`)
}

/** 重命名模型 */
export function renameModel(trainingId: string, newName: string): Promise<{ success: boolean; name: string }> {
  return apiClient.patch(`/model-repo/${trainingId}/rename`, { new_name: newName })
}

/** 删除模型 */
export function deleteModel(trainingId: string): Promise<{ success: boolean }> {
  return apiClient.delete(`/model-repo/${trainingId}`)
}