/**
 * Access token is intentionally kept in memory only. Page reloads obtain a new
 * one through the httpOnly refresh cookie, which keeps it out of localStorage.
 */
let accessToken: string | null = null

export function getAccessToken(): string | null {
  return accessToken
}

export function setAccessToken(token: string | null): void {
  accessToken = token
}
