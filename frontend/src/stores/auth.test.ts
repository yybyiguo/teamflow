import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { getAccessToken, setAccessToken } from '@/lib/session'
import type { AuthResponse, User } from '@/types'

const mocks = vi.hoisted(() => ({
  login: vi.fn(),
  register: vi.fn(),
  refresh: vi.fn(),
  logout: vi.fn(),
  me: vi.fn(),
  updateProfile: vi.fn(),
}))

vi.mock('@/api/auth', () => ({ authApi: mocks }))

import { useAuthStore } from './auth'

const user: User = {
  id: '0f9c1a8e-0000-4000-8000-000000000001',
  email: 'demo@teamflow.dev',
  full_name: '林小满',
  avatar_url: null,
}

const session: AuthResponse = {
  access_token: 'access-token',
  token_type: 'bearer',
  expires_in: 1800,
  user,
}

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    setAccessToken(null)
  })

  it('stores the session after login', async () => {
    mocks.login.mockResolvedValue(session)
    const auth = useAuthStore()

    await auth.login({ email: user.email, password: 'Password123' })

    expect(auth.isAuthenticated).toBe(true)
    expect(auth.user?.full_name).toBe('林小满')
    expect(auth.accessToken).toBe('access-token')
    expect(getAccessToken()).toBe('access-token')
  })

  it('bootstraps from the refresh cookie', async () => {
    mocks.refresh.mockResolvedValue(session)
    const auth = useAuthStore()

    await auth.bootstrap()

    expect(auth.initialized).toBe(true)
    expect(auth.isAuthenticated).toBe(true)
    expect(auth.user?.email).toBe('demo@teamflow.dev')
  })

  it('clears state when bootstrap fails', async () => {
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
    await auth.login({ email: user.email, password: 'Password123' })

    await auth.logout()

    expect(auth.isAuthenticated).toBe(false)
    expect(auth.user).toBeNull()
    expect(getAccessToken()).toBeNull()
  })
})
