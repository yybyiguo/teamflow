import axios, { type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios'

import {
  clearSessionTokens,
  getAccessToken,
  getRefreshToken,
  setSessionTokens,
} from '@/lib/session'
import type { TokenPair } from '@/types'

const BASE_URL = '/api/v1'

export const http = axios.create({
  baseURL: BASE_URL,
  timeout: 15_000,
  // 序列化数组参数为 `tag_ids=1&tag_ids=2`，与 FastAPI 的重复查询参数对齐
  paramsSerializer: { indexes: null },
})

const refreshClient = axios.create({
  baseURL: BASE_URL,
  timeout: 15_000,
})

http.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) config.headers.set('Authorization', `Bearer ${token}`)
  return config
})

let refreshPromise: Promise<TokenPair> | null = null

async function refreshAccessToken(): Promise<TokenPair> {
  const refreshToken = getRefreshToken()
  if (!refreshToken) throw new Error('No refresh token')
  const { data } = await refreshClient.post<{ data: TokenPair }>('/auth/refresh', {
    refresh_token: refreshToken,
  })
  setSessionTokens(data.data)
  return data.data
}

type RetryConfig = InternalAxiosRequestConfig & { _retry?: boolean }

http.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (!axios.isAxiosError(error)) return Promise.reject(error)

    const config = error.config as RetryConfig | undefined
    const isAuthCall = config?.url?.includes('/auth/') ?? false

    if (error.response?.status === 401 && config && !config._retry && !isAuthCall) {
      config._retry = true
      try {
        refreshPromise ??= refreshAccessToken().finally(() => {
          refreshPromise = null
        })
        const pair = await refreshPromise
        config.headers.set('Authorization', `Bearer ${pair.access_token}`)
        return await http.request(config)
      } catch {
        clearSessionTokens()
        window.dispatchEvent(new Event('teamflow:auth-expired'))
        return Promise.reject(error)
      }
    }

    return Promise.reject(error)
  },
)

export async function request<T>(config: AxiosRequestConfig): Promise<T> {
  const response = await http.request<{ data: T }>(config)
  return response.data.data
}
