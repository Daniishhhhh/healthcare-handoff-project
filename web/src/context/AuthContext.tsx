import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { clearSession, getToken, loadSession, saveSession } from '../api/session'
import type { User } from '../types'
import { AuthContext } from './auth'

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => loadSession()?.user ?? null)

  // The stored copy may be out of date: the server decides the role, and an
  // expired token is answered with 401, which signs the user out.
  useEffect(() => {
    const token = getToken()
    if (!token) return
    api.me().then(
      (fresh) => {
        if (getToken() !== token) return
        saveSession({ token, user: fresh })
        setUser(fresh)
      },
      () => {},
    )
  }, [])

  const login = (token: string, newUser: User) => {
    saveSession({ token, user: newUser })
    setUser(newUser)
  }

  const logout = () => {
    clearSession()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
