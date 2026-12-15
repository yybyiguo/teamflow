import type { TokenPair } from '@/types'

const ACCESS_KEY = 'teamflow.access_token'
const REFRESH_KEY = 'teamflow.refresh_token'

/**
 * 浏览器存储不可用时（隐私模式、无 localStorage 的测试环境）的进程内兜底，
 * 保证当前会话在内存中仍然可用。
 */
const memoryStore = new Map<string, string>()

function read(key: string): string | null {
  try {
    const value = window.localStorage.getItem(key)
    if (value !== null) return value
  } catch {
    // Storage unavailable; fall back to the in-memory store.
  }
  return memoryStore.get(key) ?? null
}

function write(key: string, value: string): void {
  memoryStore.set(key, value)
  try {
    window.localStorage.setItem(key, value)
  } catch {
    // Storage can be unavailable in private modes; the in-memory session still works.
  }
}

function remove(key: string): void {
  memoryStore.delete(key)
  try {
    window.localStorage.removeItem(key)
  } catch {
    // Ignore storage failures.
  }
}

export function getAccessToken(): string | null {
  return read(ACCESS_KEY)
}

export function getRefreshToken(): string | null {
  return read(REFRESH_KEY)
}

export function setSessionTokens(pair: TokenPair): void {
  write(ACCESS_KEY, pair.access_token)
  write(REFRESH_KEY, pair.refresh_token)
}

export function clearSessionTokens(): void {
  remove(ACCESS_KEY)
  remove(REFRESH_KEY)
}
