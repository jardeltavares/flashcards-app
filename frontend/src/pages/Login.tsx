import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BrainCircuit, Eye, EyeOff, Loader2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Login() {
  const { login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(''); setBusy(true)
    try { await login(email, password); nav('/') }
    catch (err: any) { setError(err.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-purple-50 p-4 dark:from-slate-950 dark:via-slate-900 dark:to-indigo-950">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary text-primary-foreground"><BrainCircuit size={28} /></div>
          <h1 className="text-3xl font-bold tracking-tight">Flashcards Inteligentes</h1>
          <p className="mt-2 text-sm text-muted-foreground">Aprenda mais com repetição espaçada FSRS</p>
        </div>
        <form onSubmit={submit} className="card-surface space-y-4">
          <div><label className="label">E-mail</label><input className="input" type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="voce@email.com" /></div>
          <div><label className="label">Senha</label><div className="relative"><input className="input pr-10" type={show ? 'text' : 'password'} required value={password} onChange={e => setPassword(e.target.value)} placeholder="Sua senha" /><button type="button" className="absolute right-3 top-2.5 text-muted-foreground" onClick={() => setShow(!show)}>{show ? <EyeOff size={18} /> : <Eye size={18} />}</button></div></div>
          {error && <div className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</div>}
          <button className="btn-primary w-full" disabled={busy}>{busy ? <Loader2 className="animate-spin" size={18} /> : 'Entrar'}</button>
          <div className="flex justify-between text-sm">
            <Link to="/forgot" className="text-primary hover:underline">Esqueci a senha</Link>
            <Link to="/register" className="text-primary hover:underline">Criar conta</Link>
          </div>
        </form>
      </div>
    </div>
  )
}
