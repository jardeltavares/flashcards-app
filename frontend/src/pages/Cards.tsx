import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { BookOpenText, Search, Trash2, Pencil } from 'lucide-react'
import { api, del } from '../lib/api'
import { Card, Spinner } from '../components/ui/card'
import { Input, Select } from '../components/ui/input'
import { Button } from '../components/ui/button'
import { Badge } from '../components/ui/card'

export default function Cards() {
  const nav = useNavigate()
  const [cards, setCards] = useState<any[]>([])
  const [decks, setDecks] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [deck, setDeck] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => { api<any[]>('/decks').then(setDecks).catch(() => {}) }, [])
  useEffect(() => {
    setLoading(true)
    const p = new URLSearchParams({ limit: '500' })
    if (q) p.set('q', q)
    if (deck) p.set('deck_id', deck)
    api<any[]>(`/cards?${p}`).then(setCards).catch(e => setError(e.message)).finally(() => setLoading(false))
  }, [q, deck])

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold">Todos os cartões</h1><p className="text-sm text-muted-foreground">Pesquise e gerencie seu conteúdo</p></div>
      {error && <div className="text-sm text-destructive">{error}</div>}
      <Card className="flex flex-wrap gap-3"><div className="relative min-w-[220px] flex-1"><Search className="absolute left-3 top-2.5 text-muted-foreground" size={18} /><Input className="pl-10" placeholder="Buscar frente ou verso..." value={q} onChange={e => setQ(e.target.value)} /></div><Select className="w-auto" value={deck} onChange={e => setDeck(e.target.value)}><option value="">Todos os baralhos</option>{decks.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}</Select></Card>
      {loading ? <Spinner /> : cards.length === 0 ? <Card className="py-16 text-center text-muted-foreground"><BookOpenText className="mx-auto mb-3" size={40} />Nenhum cartão encontrado.</Card> : (
        <div className="overflow-x-auto rounded-2xl border border-border bg-card"><table className="w-full text-sm"><thead className="bg-muted/50 text-left text-xs uppercase text-muted-foreground"><tr><th className="p-3">Frente</th><th className="p-3">Verso</th><th className="p-3">Tags</th><th className="p-3">Estado</th><th className="p-3"></th></tr></thead><tbody>{cards.map(c => <tr key={c.id} className="border-t border-border"><td className="max-w-xs truncate p-3 font-medium">{c.front}</td><td className="max-w-xs truncate p-3 text-muted-foreground">{c.back}</td><td className="p-3"><div className="flex flex-wrap gap-1">{c.tags.map((t: string) => <Badge key={t}>{t}</Badge>)}</div></td><td className="p-3"><Badge color={c.state === 'review' ? '#10b981' : '#6366f1'}>{c.state || 'novo'}</Badge></td><td className="p-3"><div className="flex gap-1"><Button variant="ghost" size="sm" onClick={() => nav(`/decks/${c.deck_id}`)}><Pencil size={14} /></Button><Button variant="ghost" size="sm" onClick={() => confirm('Excluir?') && del(`/cards/${c.id}`)}><Trash2 size={14} className="text-destructive" /></Button></div></td></tr>)}</tbody></table></div>
      )}
    </div>
  )
}
