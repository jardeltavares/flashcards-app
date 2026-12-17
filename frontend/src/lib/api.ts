import { API_URL } from './utils'

type Tokens = { access_token: string; refresh_token: string }

let tokens: Tokens | null = null

try {
  const raw = localStorage.getItem('fc_tokens')
  if (raw) tokens = JSON.parse(raw)
} catch { tokens = null }

export function setTokens(t: Tokens | null) {
  tokens = t
  if (t) localStorage.setItem('fc_tokens', JSON.stringify(t))
  else localStorage.removeItem('fc_tokens')
}

export function getTokens() { return tokens }

async function refresh(): Promise<boolean> {
  if (!tokens?.refresh_token) return false
  const res = await fetch(`${API_URL}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  })
  if (!res.ok) { setTokens(null); return false }
  setTokens(await res.json())
  return true
}

export async function api<T = any>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const headers: Record<string, string> = { ...(options.headers as Record<string, string> || {}) }
  if (tokens?.access_token) headers.Authorization = `Bearer ${tokens.access_token}`
  if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json'
  const res = await fetch(`${API_URL}${path}`, { ...options, headers })
  if (res.status === 401 && retry && await refresh()) return api<T>(path, options, false)
  if (!res.ok) {
    let detail = 'Erro na requisição'
    try { detail = (await res.json()).detail || detail } catch { /* ignore */ }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  if (res.status === 204) return undefined as T
  const ct = res.headers.get('content-type') || ''
  return (ct.includes('json') ? await res.json() : await res.text()) as T
}

export function post<T = any>(path: string, body: unknown) {
  return api<T>(path, { method: 'POST', body: JSON.stringify(body) })
}

export function patch<T = any>(path: string, body: unknown) {
  return api<T>(path, { method: 'PATCH', body: JSON.stringify(body) })
}

export function del(path: string) {
  return api<void>(path, { method: 'DELETE' })
}
