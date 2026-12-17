import { useEffect, useState } from 'react'
import { Save, Shield, UserRound } from 'lucide-react'
import { api, patch, post } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { Card } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'

export default function SettingsPage() {
  const { user, refreshUser } = useAuth()
  const { dark, toggle } = useTheme()
  const [profile, setProfile] = useState({ name: '', email: '' })
  const [settings, setSettings] = useState({ daily_new_limit: 20, daily_review_limit: 100, theme: 'light' })
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (user) setProfile({ name: user.name, email: user.email })
    api<any>('/users/me/settings').then(s => setSettings(s)).catch(() => {})
  }, [user])

  const save = async () => {
    setError(''); setMessage('')
    try { await patch('/users/me', profile); await patch('/users/me/settings', { ...settings, theme: dark ? 'dark' : 'light' }); await refreshUser(); setMessage('Configurações salvas.') }
    catch (e: any) { setError(e.message) }
  }
  const changePassword = async () => {
    setError(''); setMessage('')
    try { await post('/auth/password/change', passwords); setPasswords({ current_password: '', new_password: '' }); setMessage('Senha alterada.') }
    catch (e: any) { setError(e.message) }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="text-2xl font-bold">Configurações</h1>
      {message && <div className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-600">{message}</div>}
      {error && <div className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}
      <Card>
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><UserRound size={18} /> Perfil</h2>
        <div className="grid gap-3 sm:grid-cols-2"><div><label className="label">Nome</label><Input value={profile.name} onChange={e => setProfile({ ...profile, name: e.target.value })} /></div><div><label className="label">E-mail</label><Input value={profile.email} onChange={e => setProfile({ ...profile, email: e.target.value })} /></div></div>
      </Card>
      <Card>
        <h2 className="mb-4 font-semibold">Preferências de estudo</h2>
        <div className="grid gap-3 sm:grid-cols-2"><div><label className="label">Novos cartões por dia</label><Input type="number" min={0} value={settings.daily_new_limit} onChange={e => setSettings({ ...settings, daily_new_limit: Number(e.target.value) })} /></div><div><label className="label">Revisões por dia</label><Input type="number" min={0} value={settings.daily_review_limit} onChange={e => setSettings({ ...settings, daily_review_limit: Number(e.target.value) })} /></div></div>
        <label className="mt-4 flex items-center gap-3 text-sm"><input type="checkbox" checked={dark} onChange={toggle} /> Modo escuro</label>
        <div className="mt-4"><Button onClick={save}><Save size={16} /> Salvar preferências</Button></div>
      </Card>
      <Card>
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><Shield size={18} /> Alterar senha</h2>
        <div className="grid gap-3 sm:grid-cols-2"><Input type="password" placeholder="Senha atual" value={passwords.current_password} onChange={e => setPasswords({ ...passwords, current_password: e.target.value })} /><Input type="password" placeholder="Nova senha" value={passwords.new_password} onChange={e => setPasswords({ ...passwords, new_password: e.target.value })} /></div>
        <div className="mt-4"><Button onClick={changePassword}>Alterar senha</Button></div>
      </Card>
    </div>
  )
}
