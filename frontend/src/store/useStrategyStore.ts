import { defineStore } from 'pinia'
import { ref } from 'vue'
import { generateStrategy, getStrategyHistory, type GenerateStrategyParams, type GenerateStrategyResult } from '@/api/strategy'

export const useStrategyStore = defineStore('strategy', () => {
  const currentCode = ref('')
  const currentExplanation = ref('')
  const currentPlatform = ref('')
  const loading = ref(false)
  const history = ref<GenerateStrategyResult[]>([])

  async function generate(params: GenerateStrategyParams) {
    loading.value = true
    try {
      const result = await generateStrategy(params)
      currentCode.value = result.code
      currentExplanation.value = result.explanation
      currentPlatform.value = result.platform
      return result
    } finally {
      loading.value = false
    }
  }

  async function loadHistory() {
    try {
      history.value = await getStrategyHistory()
    } catch {
      history.value = []
    }
  }

  return { currentCode, currentExplanation, currentPlatform, loading, history, generate, loadHistory }
})