import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { authApi } from '@/api/auth'
import { clearSessionTokens, getRefreshToken, setSessionTokens } from '@/lib/session'
import type {
  AuthResponse,
  LoginPayload,
  RegisterPayload,
  User,
} from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loading = ref(false)
  const initialized = ref(false)

  let bootstrapPromise: Promise<void> | null = null

  const isAuthenticated = computed(() => Boolean(user.value))

  function applyAuth(payload: AuthResponse): void {
    setSessionTokens(payload)
    user.value = payload.user
    initialized.value = true
  }

  function clearSession(): void {
    clearSessionTokens()
    user.value = null
    initialized.value = true
  }

  async function login(payload: LoginPayload): Promise<void> {
    loading.value = true
    try {
      applyAuth(await authApi.login(payload))
    } finally {
      loading.value = false
    }
  }

  async function register(payload: RegisterPayload): Promise<void> {
    loading.value = true
    try {
      applyAuth(await authApi.register(payload))
    } finally {
      loading.value = false
    }
  }

  async function bootstrap(): Promise<void> {
    if (initialized.value) return
    if (bootstrapPromise) return bootstrapPromise

    bootstrapPromise = (async () => {
      const refreshToken = getRefreshToken()
      if (!refreshToken) {
        initialized.value = true
        bootstrapPromise = null
        return
      }
      try {
        const pair = await authApi.refresh(refreshToken)
        setSessionTokens(pair)
        user.value = await authApi.me()
      } catch {
        clearSessionTokens()
        user.value = null
      } finally {
        initialized.value = true
        bootstrapPromise = null
      }
    })()

    return bootstrapPromise
  }

  async function logout(): Promise<void> {
    const refreshToken = getRefreshToken()
    try {
      if (refreshToken) await authApi.logout(refreshToken)
    } catch {
      // Local session must be cleared even when revocation fails.
    } finally {
      clearSession()
    }
  }

  async function updateProfile(payload: {
    username?: string
    avatar_url?: string | null
    bio?: string | null
  }): Promise<void> {
    user.value = await authApi.updateProfile(payload)
  }

  async function changePassword(payload: {
    old_password: string
    new_password: string
  }): Promise<void> {
    await authApi.changePassword(payload)
  }

  return {
    user,
    loading,
    initialized,
    isAuthenticated,
    login,
    register,
    bootstrap,
    logout,
    updateProfile,
    changePassword,
    clearSession,
  }
})
