<template>
  <div class="api-config">
    <div class="config-header">
      <h3 class="config-title">AI API 配置</h3>
      <el-tag :type="configStatus === 'ok' ? 'success' : configStatus === 'error' ? 'danger' : 'info'" size="small">
        {{ configStatus === 'ok' ? '已连接' : configStatus === 'error' ? '连接失败' : '未配置' }}
      </el-tag>
    </div>

    <div class="config-form">
      <div class="form-item">
        <label class="form-label">API URL</label>
        <el-input v-model="form.base_url" placeholder="https://api.openai.com/v1" clearable>
          <template #prefix>
            <el-icon><Link /></el-icon>
          </template>
        </el-input>
      </div>

      <div class="form-item">
        <label class="form-label">API Key</label>
        <el-input
          v-model="form.api_key"
          :type="showApiKey ? 'text' : 'password'"
          placeholder="sk-..."
          clearable
        >
          <template #prefix>
            <el-icon><Key /></el-icon>
          </template>
          <template #suffix>
            <el-icon class="show-eye" @click="showApiKey = !showApiKey">
              <component :is="showApiKey ? 'View' : 'Hide'" />
            </el-icon>
          </template>
        </el-input>
      </div>

      <div class="form-item">
        <label class="form-label">模型名称</label>
        <el-select v-model="form.model" placeholder="选择或输入模型" filterable allow-create default-first-option style="width: 100%">
          <el-option-group label="智谱 GLM">
            <el-option label="glm-4.5-air" value="glm-4.5-air" />
            <el-option label="glm-4.5" value="glm-4.5" />
            <el-option label="glm-4" value="glm-4" />
            <el-option label="glm-4-plus" value="glm-4-plus" />
          </el-option-group>
          <el-option-group label="OpenAI">
            <el-option label="gpt-4o" value="gpt-4o" />
            <el-option label="gpt-4o-mini" value="gpt-4o-mini" />
            <el-option label="gpt-4-turbo" value="gpt-4-turbo" />
          </el-option-group>
          <el-option-group label="DeepSeek">
            <el-option label="deepseek-chat" value="deepseek-chat" />
          </el-option-group>
          <el-option-group label="通义千问">
            <el-option label="qwen-plus" value="qwen-plus" />
            <el-option label="qwen-turbo" value="qwen-turbo" />
            <el-option label="qwen-max" value="qwen-max" />
          </el-option-group>
        </el-select>
      </div>

      <el-button type="primary" :loading="saving" style="width: 100%; margin-top: 4px" @click="handleSave">
        保存配置
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Link, Key } from '@element-plus/icons-vue'
import apiClient from '@/api/index'

const showApiKey = ref(false)
const saving = ref(false)
const configStatus = ref<'ok' | 'error' | 'unknown'>('unknown')

const form = ref({
  base_url: '',
  api_key: '',
  model: '',
})

// 加载当前配置
async function loadConfig() {
  try {
    const res = await apiClient.get('/ai-config/config')
    if (res.data) {
      form.value.base_url = res.data.base_url || ''
      form.value.api_key = res.data.api_key || ''
      form.value.model = res.data.model || ''
      configStatus.value = form.value.base_url && form.value.api_key ? 'ok' : 'unknown'
    }
  } catch {
    configStatus.value = 'error'
  }
}

// 保存配置
async function handleSave() {
  // 验证
  if (!form.value.base_url.trim()) {
    ElMessage.warning('请输入 API URL')
    return
  }
  if (!/^https?:\/\//i.test(form.value.base_url.trim())) {
    ElMessage.warning('URL 必须以 http:// 或 https:// 开头')
    return
  }
  if (!form.value.api_key.trim()) {
    ElMessage.warning('请输入 API Key')
    return
  }
  if (!form.value.model.trim()) {
    ElMessage.warning('请输入模型名称')
    return
  }

  saving.value = true
  try {
    await apiClient.put('/ai-config/config', {
      base_url: form.value.base_url.trim(),
      api_key: form.value.api_key.trim(),
      model: form.value.model.trim(),
    })
    ElMessage.success('配置保存成功')
    configStatus.value = 'ok'
  } catch (e: any) {
    const msg = e?.response?.data?.detail || '保存配置失败'
    ElMessage.error(msg)
    configStatus.value = 'error'
  } finally {
    saving.value = false
  }
}

onMounted(loadConfig)
</script>

<style lang="scss" scoped>
.api-config {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  padding: 20px;
  margin-bottom: 20px;
}

.config-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.config-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.form-item {
  margin-bottom: 14px;
}

.form-label {
  display: block;
  font-size: 12px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 4px;
}

.show-eye {
  cursor: pointer;
  font-size: 16px;
  color: #909399;

  &:hover {
    color: #409eff;
  }
}
</style>
