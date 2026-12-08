import { http } from '@/api/http'
import type { AuthResponse, LoginPayload, RegisterPayload, User } from '@/types'

export const authApi = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const { data } = await http.post<AuthResponse>('/auth/login', payload)
    return data
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await http.post<AuthResponse>('/auth/register', payload)
    return data
  },

  async refresh(): Promise<AuthResponse> {
    const { data } = await http.post<AuthResponse>('/auth/refresh')
    return data
  },

  async logout(): Promise<void> {
    await http.post('/auth/logout')
  },

  async me(): Promise<User> {
    const { data } = await http.get<User>('/auth/me')
    return data
  },

  async updateProfile(payload: { full_name?: string; avatar_url?: string | null }): Promise<User> {
    const { data } = await http.patch<User>('/users/me', payload)
    return data
  },
}
