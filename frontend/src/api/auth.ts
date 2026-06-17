/** 用户认证相关 API */
import apiClient from './index'

// ================= 类型定义 =================

export interface LoginParams {
  username: string
  password: string
}

export interface RegisterParams {
  username: string
  password: string
}

export interface UserInfo {
  id: number
  username: string
  created_at: string
  last_login?: string
}

export interface LoginResult {
  token: string
  user: UserInfo
}

export interface AIConfig {
  base_url: string
  api_key: string
  model: string
}

// ================= API 函数 =================

/** 用户登录 */
export function login(data: LoginParams) {
  return apiClient.post<any, { code: number; msg: string; data: LoginResult }>('/auth/login', data)
}

/** 用户注册 */
export function register(data: RegisterParams) {
  return apiClient.post<any, { code: number; msg: string; data: { username: string } }>('/auth/register', data)
}

/** 退出登录 */
export function logout() {
  return apiClient.post('/auth/logout')
}

/** 获取当前用户信息 */
export function getCurrentUser() {
  return apiClient.get<any, { code: number; data: UserInfo }>('/auth/me')
}

/** 获取 AI 配置 */
export function getAIConfig() {
  return apiClient.get<any, { code: number; data: AIConfig | null }>('/auth/ai-config')
}

/** 保存 AI 配置 */
export function saveAIConfig(data: AIConfig) {
  return apiClient.put<any, { code: number; msg: string }>('/auth/ai-config', data)
}
