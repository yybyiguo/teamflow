import axios from 'axios'

interface ApiErrorBody {
  detail?: string
  code?: string
  errors?: Array<{ msg?: string; loc?: Array<string | number> }>
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    const detail = error.response?.data?.detail
    if (detail) return detail
    if (error.code === 'ECONNABORTED') return '请求超时，请稍后重试'
    if (!error.response) return '无法连接服务器，请确认后端已启动'
    if (error.response.status >= 500) return '服务器开小差了，请稍后重试'
  }
  return '操作失败，请稍后重试'
}
