// The only place that knows where the signed-in session is stored.
import type { User } from '../types'

const TOKEN_KEY = 'token'
const USER_KEY = 'user'

export interface Session {
  token: string
  user: User
}

export function loadSession(): Session | null {
  const token = localStorage.getItem(TOKEN_KEY)
  const user = localStorage.getItem(USER_KEY)
  if (!token || !user) return null
  try {
    return { token, user: JSON.parse(user) as User }
  } catch {
    clearSession()
    return null
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function saveSession({ token, user }: Session) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}
