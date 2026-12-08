import { http, request } from '@/api/http'
import type {
  AuthResponse,
  LoginPayload,
  RegisterPayload,
  TokenPair,
  User,
} from '@/types'

export const authApi = {
  login(payload: LoginPayload): Promise<AuthResponse> {
    return request<AuthResponse>({ method: 'POST', url: '/auth/login', data: payload })
  },

  register(payload: RegisterPayload): Promise<AuthResponse> {
    return request<AuthResponse>({ method: 'POST', url: '/auth/register', data: payload })
  },

  refresh(refreshToken: string): Promise<TokenPair> {
    return request<TokenPair>({
      method: 'POST',
      url: '/auth/refresh',
      data: { refresh_token: refreshToken },
    })
  },

  async logout(refreshToken: string): Promise<void> {
    await http.post('/auth/logout', { refresh_token: refreshToken })
  },

  me(): Promise<User> {
    return request<User>({ method: 'GET', url: '/users/me' })
  },

  updateProfile(payload: {
    username?: string
    avatar_url?: string | null
    bio?: string | null
  }): Promise<User> {
    return request<User>({ method: 'PATCH', url: '/users/me', data: payload })
  },

  async changePassword(payload: {
    old_password: string
    new_password: string
  }): Promise<void> {
    await http.post('/users/me/password', payload)
  },
}
