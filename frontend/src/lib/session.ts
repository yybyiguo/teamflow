import type { TokenPair } from '@/types'

const ACCESS_KEY = 'teamflow.access_token'
const REFRESH_KEY = 'teamflow.refresh_token'

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

export function getAccessToken(): string | null {
  return read(ACCESS_KEY)
}

export function getRefreshToken(): string | null {
  return read(REFRESH_KEY)
}

export function setSessionTokens(pair: TokenPair): void {
  try {
    window.localStorage.setItem(ACCESS_KEY, pair.access_token)
    window.localStorage.setItem(REFRESH_KEY, pair.refresh_token)
  } catch {
    // Storage can be unavailable in private modes; the in-memory session still works.
  }
}

export function clearSessionTokens(): void {
  try {
    window.localStorage.removeItem(ACCESS_KEY)
    window.localStorage.removeItem(REFRESH_KEY)
  } catch {
    // Ignore storage failures.
  }
}
