import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Users, UserCheck, UserPlus, Layers3, BookOpenText, RotateCcw, ShieldCheck, Search, Ban, CheckCircle2, KeyRound, Trash2, Pencil, Settings2 } from 'lucide-react'
import { api, del, patch, post } from '../lib/api'
import { Card, Modal } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'

export default function Admin() {
  const [stats, setStats] = useState<any>(null)
  const [users, setUsers] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [usage, setUsage] = useState<any[]>([])
  const [activity, setActivity] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [page, setPage] = useState(0)
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [systemSettings, setSystemSettings] = useState<any>(null)
  const [error, setError] = useState('')

  const load = () => {
    api<any>('/admin/stats').then(setStats).catch(e => setError(e.message))
    api<any[]>(`/admin/usage`).then(setUsage).catch(() => {})
    api<any>('/admin/activity?limit=10').then(r => setActivity(r.items)).catch(() => {})
    api<any>('/admin/settings').then(setSystemSettings).catch(() => {})
    api<any>(`/admin/users?q=${encodeURIComponent(q)}&skip=${page * 20}&limit=20`).then(r => { setUsers(r.items); setTotal(r.total) }).catch(e => setError(e.message))
  }
  useEffect(() => { load() }, [page])
  useEffect(() => { const t = setTimeout(load, 300); return () => clearTimeout(t) }, [q])

  const create = async () => {
    try { await post('/admin/users', form); setModal(false); setForm({ name: '', email: '', password: '' }); load() }
    catch (e: any) { setError(e.message) }
  }
  const act = async (fn: Promise<any>) => { try { await fn; load() } catch (e: any) { setError(e.message) } }

  if (!stats) return <div className="p-8">Carregando...</div>
  const cards = [
    { label: 'Total de usuários', value: stats.total_users, icon: Users, color: 'text-indigo-500' },
    { label: 'Usuários ativos', value: stats.active_users, icon: UserCheck, color: 'text-emerald-500' },
    { label: 'Novos (7 dias)', value: stats.new_users_7d, icon: UserPlus, color: 'text-blue-500' },
    { label: 'Total de baralhos', value: stats.total_decks, icon: Layers3, color: 'text-violet-500' },
    { label: 'Total de cartões', value: stats.total_cards, icon: BookOpenText, color: 'text-amber-500' },
    { label: 'Total de revisões', value: stats.total_reviews, icon: RotateCcw, color: 'text-pink-500' },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between"><div><h1 className="text-2xl font-bold">Painel administrativo</h1><p className="text-sm text-muted-foreground"><ShieldCheck className="inline" size={14} /> Acesso restrito</p></div><Button onClick={() => setModal(true)}><UserPlus size={18} /> Novo usuário</Button></div>
      {error && <div className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">{cards.map(c => <Card key={c.label} className="flex items-center gap-4"><div className="rounded-xl bg-muted p-3"><c.icon className={c.color} size={22} /></div><div><p className="text-2xl font-bold">{c.value}</p><p className="text-xs text-muted-foreground">{c.label}</p></div></Card>)}</div>
      <Card><h2 className="mb-4 font-semibold">Utilização nos últimos 7 dias</h2><div className="h-64"><ResponsiveContainer width="100%" height="100%"><BarChart data={usage}><CartesianGrid strokeDasharray="3 3" className="opacity-20" /><XAxis dataKey="date" fontSize={11} /><YAxis fontSize={11} allowDecimals={false} /><Tooltip /><Bar dataKey="reviews" fill="#6366f1" radius={[4, 4, 0, 0]} /><Bar dataKey="new_users" fill="#10b981" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="font-semibold">Usuários ({total})</h2><div className="relative"><Search className="absolute left-3 top-2.5 text-muted-foreground" size={16} /><Input className="w-64 pl-9" placeholder="Pesquisar..." value={q} onChange={e => { setQ(e.target.value); setPage(0) }} /></div></div>
        <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="bg-muted/50 text-left text-xs uppercase text-muted-foreground"><tr><th className="p-3">Nome</th><th className="p-3">E-mail</th><th className="p-3">Perfil</th><th className="p-3">Status</th><th className="p-3">Ações</th></tr></thead><tbody>{users.map(u => <tr key={u.id} className="border-t border-border"><td className="p-3 font-medium">{u.name}</td><td className="p-3 text-muted-foreground">{u.email}</td><td className="p-3">{u.role}</td><td className="p-3">{u.is_blocked ? <span className="text-destructive">Bloqueado</span> : u.is_active ? <span className="text-emerald-500">Ativo</span> : <span className="text-muted-foreground">Inativo</span>}</td><td className="p-3"><div className="flex gap-1">
          <Button variant="ghost" size="sm" title="Editar" onClick={() => { const name = prompt('Nome', u.name); const email = prompt('E-mail', u.email); const role = prompt('Perfil (admin/user)', u.role); if (name && email && role) act(patch(`/admin/users/${u.id}`, { name, email, role })) }}><Pencil size={15} /></Button>
          <Button variant="ghost" size="sm" title={u.is_blocked ? 'Desbloquear' : 'Bloquear'} onClick={() => act(patch(`/admin/users/${u.id}/block?blocked=${!u.is_blocked}`, {}))}>{u.is_blocked ? <CheckCircle2 size={15} /> : <Ban size={15} />}</Button>
          <Button variant="ghost" size="sm" title="Redefinir senha" onClick={() => { const p = prompt('Nova senha (mín. 8 caracteres)'); if (p) act(post(`/admin/users/${u.id}/reset-password?new_password=${encodeURIComponent(p)}`, {})) }}><KeyRound size={15} /></Button>
          <Button variant="ghost" size="sm" title="Excluir" onClick={() => confirm('Excluir usuário?') && act(del(`/admin/users/${u.id}`))}><Trash2 size={15} className="text-destructive" /></Button>
        </div></td></tr>)}</tbody></table></div>
        <div className="mt-4 flex items-center justify-between text-sm"><span>Página {page + 1}</span><div className="flex gap-2"><Button variant="outline" size="sm" disabled={page === 0} onClick={() => setPage(page - 1)}>Anterior</Button><Button variant="outline" size="sm" disabled={(page + 1) * 20 >= total} onClick={() => setPage(page + 1)}>Próxima</Button></div></div>
      </Card>
      {systemSettings && <Card><h2 className="mb-4 flex items-center gap-2 font-semibold"><Settings2 size={18} /> Configurações do sistema</h2><div className="grid gap-3 sm:grid-cols-2"><div><label className="label">Nome da aplicação</label><Input value={systemSettings.app_name} onChange={e => setSystemSettings({ ...systemSettings, app_name: e.target.value })} /></div><div><label className="label">Limite de requisições/min</label><Input type="number" value={systemSettings.rate_limit_per_minute} onChange={e => setSystemSettings({ ...systemSettings, rate_limit_per_minute: Number(e.target.value) })} /></div><div><label className="label">Expiração do access token (min)</label><Input type="number" value={systemSettings.access_token_minutes} onChange={e => setSystemSettings({ ...systemSettings, access_token_minutes: Number(e.target.value) })} /></div><div><label className="label">Expiração do refresh token (dias)</label><Input type="number" value={systemSettings.refresh_token_days} onChange={e => setSystemSettings({ ...systemSettings, refresh_token_days: Number(e.target.value) })} /></div></div><div className="mt-4"><Button onClick={() => act(patch('/admin/settings', systemSettings).then(setSystemSettings))}>Salvar configurações</Button></div></Card>}
      <Card><h2 className="mb-4 font-semibold">Atividade recente</h2><div className="space-y-2">{activity.length ? activity.map(a => <div key={a.id} className="flex justify-between border-b border-border pb-2 text-sm last:border-0"><span className="font-medium">{a.action}</span><span className="text-muted-foreground">{a.details} · {new Date(a.created_at).toLocaleString('pt-BR')}</span></div>) : <p className="text-sm text-muted-foreground">Sem atividades.</p>}</div></Card>
      <Modal open={modal} onClose={() => setModal(false)} title="Criar usuário"><div className="space-y-3"><Input placeholder="Nome" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /><Input placeholder="E-mail" type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /><Input placeholder="Senha" type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /><div className="flex justify-end gap-2"><Button variant="outline" onClick={() => setModal(false)}>Cancelar</Button><Button onClick={create}>Criar</Button></div></div></Modal>
    </div>
  )
}
