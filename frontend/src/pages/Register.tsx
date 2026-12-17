import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BrainCircuit } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Register() {
  const { register } = useAuth()
  const nav = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(''); setBusy(true)
    try { await register(form.name, form.email, form.password); nav('/') }
    catch (err: any) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-purple-50 p-4 dark:from-slate-950 dark:via-slate-900 dark:to-indigo-950">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center"><div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary text-primary-foreground"><BrainCircuit size={28} /></div><h1 className="text-2xl font-bold">Criar sua conta</h1></div>
        <form onSubmit={submit} className="card-surface space-y-4">
          <div><label className="label">Nome</label><input className="input" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></div>
          <div><label className="label">E-mail</label><input className="input" type="email" required value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></div>
          <div><label className="label">Senha (mín. 8 caracteres)</label><input className="input" type="password" minLength={8} required value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></div>
          {error && <div className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</div>}
          <button className="btn-primary w-full" disabled={busy}>{busy ? 'Criando...' : 'Cadastrar'}</button>
          <p className="text-center text-sm">Já tem conta? <Link className="text-primary hover:underline" to="/login">Entrar</Link></p>
        </form>
      </div>
    </div>
  )
}
