import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { BrainCircuit, RotateCcw, Zap, Check, PartyPopper } from 'lucide-react'
import { api, post } from '../lib/api'
import { Button } from '../components/ui/button'
import { Card, Spinner } from '../components/ui/card'

type QueueItem = { card_id: number; deck_id: number; type: string; front: string; back: string; notes: string; image_url: string | null; choices: string | null; state: string }
const ratings = [
  { value: 1, label: 'De novo', sub: 'Não lembrei', cls: 'bg-red-500 hover:bg-red-600', icon: RotateCcw },
  { value: 2, label: 'Difícil', sub: 'Tive dificuldade', cls: 'bg-orange-500 hover:bg-orange-600', icon: Zap },
  { value: 3, label: 'Bom', sub: 'Lembrei corretamente', cls: 'bg-emerald-500 hover:bg-emerald-600', icon: Check },
  { value: 4, label: 'Fácil', sub: 'Lembrei com facilidade', cls: 'bg-blue-500 hover:bg-blue-600', icon: PartyPopper },
]

export default function Study() {
  const [params] = useSearchParams()
  const deck = params.get('deck')
  const [queue, setQueue] = useState<QueueItem[]>([])
  const [index, setIndex] = useState(0)
  const [revealed, setRevealed] = useState(false)
  const [session, setSession] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [done, setDone] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      api<QueueItem[]>(`/study/queue?limit=50${deck ? `&deck_id=${deck}` : ''}`),
      post<{ id: number }>('/study/sessions', { deck_id: deck ? Number(deck) : null }),
    ]).then(([q, s]) => { setQueue(q); setSession(s.id) }).catch(e => setError(e.message)).finally(() => setLoading(false))
    return () => { /* session ended on unmount best-effort */ }
  }, [deck])

  const answer = async (rating: number) => {
    const item = queue[index]
    try { await post('/study/answer', { card_id: item.card_id, rating }) } catch (e: any) { setError(e.message) }
    setDone(d => d + 1)
    setRevealed(false)
    setIndex(i => i + 1)
  }

  if (loading) return <Spinner />
  if (error) return <div className="card-surface text-destructive">{error}</div>
  if (!queue.length) return <Card className="py-20 text-center"><PartyPopper className="mx-auto mb-4 text-emerald-500" size={48} /><h1 className="text-xl font-bold">Tudo em dia!</h1><p className="mt-2 text-muted-foreground">Não há cartões para estudar agora. Volte mais tarde.</p><Link to="/decks" className="btn-outline mt-6 inline-flex">Ver baralhos</Link></Card>
  if (index >= queue.length) {
    if (session) post(`/study/sessions/${session}/end`, {}).catch(() => {})
    return <Card className="py-20 text-center"><PartyPopper className="mx-auto mb-4 text-emerald-500" size={48} /><h1 className="text-xl font-bold">Sessão concluída!</h1><p className="mt-2 text-muted-foreground">Você revisou {done} cartões.</p><Link to="/" className="btn-primary mt-6 inline-flex">Voltar ao painel</Link></Card>
  }

  const item = queue[index]
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between text-sm text-muted-foreground"><span>Cartão {index + 1} de {queue.length}</span><span>{done} respondidos</span></div>
      <div className="h-2 overflow-hidden rounded-full bg-muted"><div className="h-full bg-primary transition-all" style={{ width: `${(index / queue.length) * 100}%` }} /></div>
      <Card className="min-h-[320px] p-8">
        <div className="mb-4 flex items-center gap-2"><BrainCircuit className="text-primary" size={20} /><span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{item.type.replace('_', ' ')} · {item.state}</span></div>
        <div className="prose dark:prose-invert"><h2 className="mb-6 text-2xl font-semibold whitespace-pre-wrap">{item.front}</h2>
          {item.choices && <div className="mb-5 space-y-2">{JSON.parse(item.choices).map((c: string, i: number) => <div key={i} className="rounded-lg border border-border p-3 text-sm">{String.fromCharCode(65 + i)}) {c}</div>)}</div>}
          {item.image_url && <img src={item.image_url} alt="Imagem do cartão" className="mb-5 max-h-64 rounded-xl" />}
          {revealed && <div className="animate-[fadeIn_.25s] border-t border-border pt-6"><p className="text-lg whitespace-pre-wrap">{item.back}</p>{item.notes && <p className="mt-4 text-sm italic text-muted-foreground">{item.notes}</p>}</div>}
        </div>
      </Card>
      {!revealed ? <Button className="w-full" onClick={() => setRevealed(true)}>Mostrar resposta</Button> : <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{ratings.map(r => <button key={r.value} onClick={() => answer(r.value)} className={`flex flex-col items-center gap-1 rounded-xl px-2 py-3 text-sm font-semibold text-white transition active:scale-95 ${r.cls}`}><r.icon size={18} />{r.label}<span className="text-[10px] font-normal opacity-80">{r.sub}</span></button>)}</div>}
    </div>
  )
}
