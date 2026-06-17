<template>
  <div class="strategy-editor">
    <div ref="editorContainer" class="editor-container"></div>
    <LoadingSpinner v-if="loading" :size="20" text="加载编辑器中..." />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import loader from '@monaco-editor/loader'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const props = withDefaults(defineProps<{
  modelValue: string
  language?: string
  readonly?: boolean
}>(), {
  language: 'python',
  readonly: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const editorContainer = ref<HTMLElement | null>(null)
const loading = ref(true)
let editor: any = null

onMounted(async () => {
  try {
    const monaco = await loader.init()
    if (editorContainer.value) {
      editor = monaco.editor.create(editorContainer.value, {
        value: props.modelValue,
        language: props.language,
        theme: 'vs-dark',
        fontSize: 14,
        lineNumbers: 'on',
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        automaticLayout: true,
        readOnly: props.readonly,
        tabSize: 4,
      })

      editor.onDidChangeModelContent(() => {
        emit('update:modelValue', editor.getValue())
      })
    }
  } catch (e) {
    console.error('Monaco Editor 加载失败:', e)
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  editor?.dispose()
})

watch(() => props.language, (lang) => {
  if (editor) {
    const monaco = editor.getModel()?.getOptions()
    editor.updateOptions({ language: lang })
  }
})
</script>

<style lang="scss" scoped>
.strategy-editor {
  position: relative;
  min-height: 300px;
  border-radius: 6px;
  overflow: hidden;
}
.editor-container {
  width: 100%;
  height: 400px;
}
</style>