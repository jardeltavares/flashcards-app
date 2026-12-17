import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, getTokens, setTokens } from '../lib/api'

type User = { id: number; name: string; email: string; role: 'admin' | 'user' }
type AuthCtx = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}
const Ctx = createContext<AuthCtx>(null as any)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = async () => {
    if (!getTokens()) { setUser(null); setLoading(false); return }
    try { setUser(await api<User>('/auth/me')) }
    catch { setTokens(null); setUser(null) }
    finally { setLoading(false) }
  }

  useEffect(() => { refreshUser() }, [])

  const login = async (email: string, password: string) => {
    const t = await api<{ access_token: string; refresh_token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
    setTokens(t)
    await refreshUser()
  }

  const register = async (name: string, email: string, password: string) => {
    const t = await api<{ access_token: string; refresh_token: string }>('/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) })
    setTokens(t)
    await refreshUser()
  }

  const logout = async () => {
    try {
      if (getTokens()) await api('/auth/logout', { method: 'POST', body: JSON.stringify({ refresh_token: getTokens()!.refresh_token }) })
    } catch { /* ignore */ }
    setTokens(null)
    setUser(null)
  }

  return <Ctx.Provider value={{ user, loading, login, register, logout, refreshUser }}>{children}</Ctx.Provider>
}

export const useAuth = () => useContext(Ctx)
