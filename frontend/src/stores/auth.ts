import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { authApi } from '@/api/auth'
import { setAccessToken } from '@/lib/session'
import type { AuthResponse, LoginPayload, RegisterPayload, User } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const accessToken = ref<string | null>(null)
  const loading = ref(false)
  const initialized = ref(false)

  let bootstrapPromise: Promise<void> | null = null

  const isAuthenticated = computed(() => Boolean(user.value && accessToken.value))

  function applySession(payload: AuthResponse): void {
    accessToken.value = payload.access_token
    user.value = payload.user
    initialized.value = true
    setAccessToken(payload.access_token)
  }

  function clearSession(): void {
    accessToken.value = null
    user.value = null
    initialized.value = true
    setAccessToken(null)
  }

  function handleRefreshed(event: Event): void {
    const detail = (event as CustomEvent<AuthResponse>).detail
    if (detail?.access_token) applySession(detail)
  }

  if (typeof window !== 'undefined') {
    window.addEventListener('teamflow:session-refreshed', handleRefreshed)
  }

  async function login(payload: LoginPayload): Promise<void> {
    loading.value = true
    try {
      applySession(await authApi.login(payload))
    } finally {
      loading.value = false
    }
  }

  async function register(payload: RegisterPayload): Promise<void> {
    loading.value = true
    try {
      applySession(await authApi.register(payload))
    } finally {
      loading.value = false
    }
  }

  async function bootstrap(): Promise<void> {
    if (initialized.value) return
    if (bootstrapPromise) return bootstrapPromise

    bootstrapPromise = (async () => {
      try {
        applySession(await authApi.refresh())
      } catch {
        clearSession()
      } finally {
        initialized.value = true
        bootstrapPromise = null
      }
    })()

    return bootstrapPromise
  }

  async function updateProfile(payload: {
    full_name?: string
    avatar_url?: string | null
  }): Promise<void> {
    user.value = await authApi.updateProfile(payload)
  }

  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } catch {
      // The local session must still be cleared if the server call fails.
    } finally {
      clearSession()
    }
  }

  return {
    user,
    accessToken,
    loading,
    initialized,
    isAuthenticated,
    login,
    register,
    bootstrap,
    updateProfile,
    logout,
    clearSession,
  }
})
