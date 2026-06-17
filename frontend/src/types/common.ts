/** 通用分页响应 */
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

/** 通用API响应 */
export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}