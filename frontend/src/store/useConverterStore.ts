import { defineStore } from 'pinia'
import { ref } from 'vue'
import { convertStrategy, getConverterPlatforms, type ConvertRequest, type ConverterPlatform } from '@/api/converter'

export const useConverterStore = defineStore('converter', () => {
  const convertedCode = ref('')
  const loading = ref(false)
  const platforms = ref<ConverterPlatform[]>([])
  const error = ref('')

  async function loadPlatforms() {
    try {
      platforms.value = await getConverterPlatforms()
    } catch {
      // 使用本地常量作为 fallback
    }
  }

  async function convert(params: ConvertRequest) {
    loading.value = true
    error.value = ''
    try {
      const result = await convertStrategy(params)
      convertedCode.value = result.code
      return result
    } catch (e: any) {
      error.value = e.response?.data?.detail || e.message || '转换失败'
      throw e
    } finally {
      loading.value = false
    }
  }

  return { convertedCode, loading, platforms, error, loadPlatforms, convert }
})
