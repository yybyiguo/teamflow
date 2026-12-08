import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  clearSessionTokens,
  getAccessToken,
  getRefreshToken,
  setSessionTokens,
} from '@/lib/session'
import type { AuthResponse, User } from '@/types'

const mocks = vi.hoisted(() => ({
  login: vi.fn(),
  register: vi.fn(),
  refresh: vi.fn(),
  logout: vi.fn(),
  me: vi.fn(),
  updateProfile: vi.fn(),
  changePassword: vi.fn(),
}))

vi.mock('@/api/auth', () => ({ authApi: mocks }))

import { useAuthStore } from './auth'

const user: User = {
  id: 1,
  email: 'demo@teamflow.dev',
  username: 'demo',
  avatar_url: null,
  bio: null,
}

const session: AuthResponse = {
  access_token: 'access-token',
  refresh_token: 'refresh-token',
  user,
}

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    clearSessionTokens()
  })

  it('stores the session after login', async () => {
    mocks.login.mockResolvedValue(session)
    const auth = useAuthStore()

    await auth.login({ login: 'demo@teamflow.dev', password: 'Password123' })

    expect(auth.isAuthenticated).toBe(true)
    expect(auth.user?.username).toBe('demo')
    expect(getAccessToken()).toBe('access-token')
    expect(getRefreshToken()).toBe('refresh-token')
  })

  it('bootstraps using the refresh token and current user', async () => {
    setSessionTokens({ access_token: 'old', refresh_token: 'old-refresh' })
    mocks.refresh.mockResolvedValue({
      access_token: 'new-access',
      refresh_token: 'new-refresh',
    })
    mocks.me.mockResolvedValue(user)
    const auth = useAuthStore()

    await auth.bootstrap()

    expect(auth.initialized).toBe(true)
    expect(auth.isAuthenticated).toBe(true)
    expect(getAccessToken()).toBe('new-access')
    expect(getRefreshToken()).toBe('new-refresh')
  })

  it('clears state when bootstrap refresh fails', async () => {
    setSessionTokens({ access_token: 'old', refresh_token: 'bad-refresh' })
    mocks.refresh.mockRejectedValue(new Error('401'))
    const auth = useAuthStore()

    await auth.bootstrap()

    expect(auth.initialized).toBe(true)
    expect(auth.isAuthenticated).toBe(false)
    expect(getAccessToken()).toBeNull()
  })

  it('clears the local session even if logout fails', async () => {
    mocks.login.mockResolvedValue(session)
    mocks.logout.mockRejectedValue(new Error('network down'))
    const auth = useAuthStore()
    await auth.login({ login: 'demo', password: 'Password123' })

    await auth.logout()

    expect(auth.isAuthenticated).toBe(false)
    expect(auth.user).toBeNull()
    expect(getAccessToken()).toBeNull()
    expect(getRefreshToken()).toBeNull()
  })
})
