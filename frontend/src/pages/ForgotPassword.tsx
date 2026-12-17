import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { post } from '../lib/api'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [params] = useSearchParams()
  const [token, setToken] = useState(params.get('token') || '')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const request = async (e: FormEvent) => {
    e.preventDefault(); setError('')
    try {
      const r = await post<{ token?: string }>('/auth/password/request', { email })
      if (r.token) setToken(r.token)
      setMessage('Se o e-mail existir, um token de recuperação foi gerado.')
    } catch (err: any) { setError(err.message) }
  }
  const reset = async (e: FormEvent) => {
    e.preventDefault(); setError('')
    try { await post('/auth/password/reset', { token, new_password: password }); setMessage('Senha redefinida com sucesso!') }
    catch (err: any) { setError(err.message) }
  }
  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <div className="w-full max-w-md space-y-4">
        <h1 className="text-center text-2xl font-bold">Recuperar senha</h1>
        <form onSubmit={request} className="card-surface space-y-3">
          <label className="label">E-mail</label><input className="input" type="email" required value={email} onChange={e => setEmail(e.target.value)} />
          <button className="btn-primary w-full">Solicitar recuperação</button>
        </form>
        {token && <form onSubmit={reset} className="card-surface space-y-3">
          <label className="label">Token recebido</label><input className="input" value={token} onChange={e => setToken(e.target.value)} />
          <label className="label">Nova senha</label><input className="input" type="password" minLength={8} required value={password} onChange={e => setPassword(e.target.value)} />
          <button className="btn-primary w-full">Redefinir senha</button>
        </form>}
        {message && <div className="rounded-lg bg-emerald-500/10 p-3 text-center text-sm text-emerald-600">{message}</div>}
        {error && <div className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}
        <p className="text-center text-sm"><Link className="text-primary" to="/login">Voltar ao login</Link></p>
      </div>
    </div>
  )
}
