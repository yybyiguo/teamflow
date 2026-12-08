import axios, {
  type AxiosError,
  type InternalAxiosRequestConfig,
} from 'axios'

import { getAccessToken, setAccessToken } from '@/lib/session'
import type { AuthResponse } from '@/types'

const BASE_URL = '/api/v1'

export const http = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,
  timeout: 15_000,
})

const refreshClient = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,
  timeout: 15_000,
})

http.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) config.headers.set('Authorization', `Bearer ${token}`)
  return config
})

let refreshPromise: Promise<string> | null = null

async function refreshAccessToken(): Promise<string> {
  const { data } = await refreshClient.post<AuthResponse>('/auth/refresh')
  setAccessToken(data.access_token)
  window.dispatchEvent(new CustomEvent<AuthResponse>('teamflow:session-refreshed', { detail: data }))
  return data.access_token
}

type RetryConfig = InternalAxiosRequestConfig & { _retry?: boolean }

http.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetryConfig | undefined
    const isAuthCall = config?.url?.includes('/auth/') ?? false

    if (error.response?.status === 401 && config && !config._retry && !isAuthCall) {
      config._retry = true
      try {
        refreshPromise ??= refreshAccessToken().finally(() => {
          refreshPromise = null
        })
        const token = await refreshPromise
        config.headers.set('Authorization', `Bearer ${token}`)
        return await http.request(config)
      } catch {
        window.dispatchEvent(new Event('teamflow:auth-expired'))
        return Promise.reject(error)
      }
    }

    return Promise.reject(error)
  },
)
