import { defineStore } from 'pinia'
import { ref } from 'vue'
import { startTraining, getTrainingStatus, evaluateModel, type ModelConfig, type TrainingStatus, type ModelEvaluation } from '@/api/model'

export const useModelStore = defineStore('model', () => {
  const trainingStatus = ref<TrainingStatus | null>(null)
  const evaluation = ref<ModelEvaluation | null>(null)
  const loading = ref(false)

  async function train(config: ModelConfig) {
    loading.value = true
    try {
      const { id } = await startTraining(config)
      trainingStatus.value = { id, status: 'pending', progress: 0 }
      return id
    } finally {
      loading.value = false
    }
  }

  async function pollStatus(id: string) {
    try {
      trainingStatus.value = await getTrainingStatus(id)
      if (trainingStatus.value.status === 'completed' || trainingStatus.value.status === 'failed') {
        if (trainingStatus.value.status === 'completed') {
          evaluation.value = await evaluateModel(id)
        }
        return true
      }
      return false
    } catch {
      return false
    }
  }

  return { trainingStatus, evaluation, loading, train, pollStatus }
})