import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { BookOpenText, BrainCircuit, Flame, Layers3, Play, Timer, TrendingUp, ClockAlert, GraduationCap } from 'lucide-react'
import { api } from '../lib/api'
import { Card } from '../components/ui/card'
import { Spinner } from '../components/ui/card'

type Stats = { total_cards: number; total_decks: number; due_today: number; overdue: number; learned: number; streak_days: number; total_study_time_minutes: number; reviews_today: number; new_available: number }

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [chart, setChart] = useState<any[]>([])
  const [history, setHistory] = useState<any[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api<Stats>('/users/me/dashboard').then(setStats).catch(e => setError(e.message))
    api<any[]>('/study/reviews?limit=200').then(setChart).catch(() => {})
    api<any[]>('/users/me/history?limit=5').then(setHistory).catch(() => {})
  }, [])

  if (error) return <div className="card-surface text-destructive">{error}</div>
  if (!stats) return <Spinner />

  const cards = [
    { label: 'Total de cartões', value: stats.total_cards, icon: BookOpenText, color: 'text-indigo-500' },
    { label: 'Total de baralhos', value: stats.total_decks, icon: Layers3, color: 'text-violet-500' },
    { label: 'Para estudar hoje', value: stats.due_today, icon: ClockAlert, color: 'text-orange-500' },
    { label: 'Revisões atrasadas', value: stats.overdue, icon: TrendingUp, color: 'text-red-500' },
    { label: 'Cartões aprendidos', value: stats.learned, icon: GraduationCap, color: 'text-emerald-500' },
    { label: 'Sequência de dias', value: stats.streak_days, icon: Flame, color: 'text-amber-500' },
    { label: 'Tempo de estudo', value: `${Math.floor(stats.total_study_time_minutes / 60)}h ${stats.total_study_time_minutes % 60}m`, icon: Timer, color: 'text-blue-500' },
    { label: 'Revisões hoje', value: stats.reviews_today, icon: BrainCircuit, color: 'text-pink-500' },
  ]

  const chartData = chart.reduce((acc: any[], r) => {
    const day = new Date(r.reviewed_at).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })
    const found = acc.find(x => x.dia === day)
    if (found) found.revisoes++
    else acc.push({ dia: day, revisoes: 1 })
    return acc
  }, []).reverse().slice(-12)

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 p-6 text-white shadow-lg sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold">Bem-vindo de volta!</h1><p className="mt-1 text-sm text-white/80">{stats.due_today > 0 ? `Você tem ${stats.due_today} cartões esperando por você.` : 'Tudo em dia! Continue assim.'}</p></div>
        <Link to="/study" className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-6 py-3 font-bold text-indigo-600 shadow transition hover:scale-[1.02]"><Play size={20} fill="currentColor" /> COMEÇAR A ESTUDAR</Link>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {cards.map(c => <Card key={c.label} className="flex items-center gap-4"><div className={`rounded-xl bg-muted p-3 ${c.color}`}><c.icon size={22} /></div><div><p className="text-2xl font-bold">{c.value}</p><p className="text-xs text-muted-foreground">{c.label}</p></div></Card>)}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="mb-4 font-semibold">Evolução das revisões</h2>
          <div className="h-64">
            {chartData.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#6366f1" stopOpacity={0.5} /><stop offset="100%" stopColor="#6366f1" stopOpacity={0} /></linearGradient></defs><CartesianGrid strokeDasharray="3 3" className="opacity-20" /><XAxis dataKey="dia" fontSize={11} /><YAxis fontSize={11} allowDecimals={false} /><Tooltip /><Area type="monotone" dataKey="revisoes" stroke="#6366f1" fill="url(#g)" strokeWidth={2} /></AreaChart></ResponsiveContainer> : <p className="flex h-full items-center justify-center text-sm text-muted-foreground">Estude cartões para ver seu gráfico</p>}
          </div>
        </Card>
        <Card>
          <h2 className="mb-4 font-semibold">Atividade recente</h2>
          <div className="space-y-3">
            {history.length ? history.map(h => <div key={h.id} className="flex items-center justify-between border-b border-border pb-2 text-sm last:border-0"><span className="text-muted-foreground">Cartão #{h.card_id}</span><span className="font-medium">{['De novo', 'Difícil', 'Bom', 'Fácil'][h.rating - 1]}</span></div>) : <p className="text-sm text-muted-foreground">Nenhuma atividade ainda.</p>}
          </div>
        </Card>
      </div>
    </div>
  )
}
