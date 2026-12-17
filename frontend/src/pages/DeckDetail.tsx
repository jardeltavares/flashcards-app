import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, Plus, Pencil, Trash2, GraduationCap } from 'lucide-react'
import { api, del, post, patch } from '../lib/api'
import { Badge, Card, Modal, Spinner } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Input, Select, Textarea } from '../components/ui/input'

type CardItem = { id: number; front: string; back: string; type: string; tags: string[]; notes: string; state: string | null; suspended: boolean }
const empty = { type: 'basic', front: '', back: '', notes: '', tags: '', choices: '', correct_answer: '', image_url: '' }

export default function DeckDetail() {
  const { id } = useParams()
  const [cards, setCards] = useState<CardItem[]>([])
  const [deck, setDeck] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState<number | null>(null)
  const [form, setForm] = useState(empty)
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    Promise.all([api<any>(`/decks/${id}`), api<CardItem[]>(`/cards?deck_id=${id}&limit=500`)]).then(([d, c]) => { setDeck(d); setCards(c) }).catch(e => setError(e.message)).finally(() => setLoading(false))
  }
  useEffect(() => { load() }, [id])

  const openNew = () => { setEditing(null); setForm(empty); setModal(true) }
  const openEdit = (c: CardItem) => { setEditing(c.id); setForm({ type: c.type, front: c.front, back: c.back, notes: c.notes, tags: c.tags.join(', '), choices: '', correct_answer: '', image_url: '' }); setModal(true) }
  const save = async () => {
    setError('')
    try {
      const body: any = { type: form.type, front: form.front, back: form.back, notes: form.notes, tags: form.tags.split(',').map(t => t.trim()).filter(Boolean), image_url: form.image_url || null }
      if (form.type === 'multiple_choice' && form.choices) body.choices = form.choices.split('\n').map(x => x.trim()).filter(Boolean)
      if (form.type === 'cloze') body.correct_answer = form.correct_answer
      if (editing) await patch(`/cards/${editing}`, body)
      else await post(`/cards?deck_id=${id}`, body)
      setModal(false); load()
    } catch (e: any) { setError(e.message) }
  }

  if (loading) return <Spinner />
  if (error) return <div className="card-surface text-destructive">{error}</div>

  return (
    <div className="space-y-6">
      <Link to="/decks" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-primary"><ArrowLeft size={16} /> Voltar aos baralhos</Link>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold">{deck?.name}</h1><p className="text-sm text-muted-foreground">{deck?.description} · {cards.length} cartões</p></div>
        <div className="flex gap-2"><Link to={`/study?deck=${id}`} className="btn-primary"><GraduationCap size={18} /> Estudar</Link><Button onClick={openNew}><Plus size={18} /> Novo cartão</Button></div>
      </div>
      {cards.length === 0 ? <Card className="py-16 text-center text-muted-foreground">Este baralho ainda não tem cartões.</Card> : (
        <div className="grid gap-3 md:grid-cols-2">
          {cards.map(c => <Card key={c.id} className="flex flex-col justify-between">
            <div><div className="mb-2 flex items-center justify-between"><Badge color={c.state === 'review' ? '#10b981' : '#6366f1'}>{c.state || 'novo'}</Badge><span className="text-xs text-muted-foreground">{c.type}</span></div><p className="font-medium">{c.front}</p><p className="mt-2 text-sm text-muted-foreground">{c.back}</p>{c.notes && <p className="mt-2 text-xs italic text-muted-foreground">{c.notes}</p>}</div>
            <div className="mt-4 flex items-center justify-between border-t border-border pt-3"><div className="flex flex-wrap gap-1">{c.tags.map(t => <Badge key={t}>{t}</Badge>)}</div><div className="flex gap-1"><Button variant="ghost" size="sm" onClick={() => openEdit(c)}><Pencil size={14} /></Button><Button variant="ghost" size="sm" onClick={() => confirm('Excluir cartão?') && del(`/cards/${c.id}`).then(load)}><Trash2 size={14} className="text-destructive" /></Button></div></div>
          </Card>)}
        </div>
      )}
      <Modal open={modal} onClose={() => setModal(false)} title={editing ? 'Editar cartão' : 'Novo cartão'}>
        <div className="space-y-3">
          <div><label className="label">Formato</label><Select value={form.type} onChange={e => setForm({ ...form, type: e.target.value })}><option value="basic">Pergunta e resposta</option><option value="multiple_choice">Múltipla escolha</option><option value="true_false">Verdadeiro ou falso</option><option value="cloze">Preencher lacunas</option><option value="image_occlusion">Imagem com identificação</option></Select></div>
          <div><label className="label">Frente / pergunta</label><Textarea value={form.front} onChange={e => setForm({ ...form, front: e.target.value })} /></div>
          {form.type === 'multiple_choice' && <div><label className="label">Opções (uma por linha)</label><Textarea value={form.choices} onChange={e => setForm({ ...form, choices: e.target.value })} /></div>}
          {form.type === 'cloze' && <div><label className="label">Resposta da lacuna</label><Input value={form.correct_answer} onChange={e => setForm({ ...form, correct_answer: e.target.value })} /></div>}
          <div><label className="label">Verso / resposta</label><Textarea value={form.back} onChange={e => setForm({ ...form, back: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-3"><div><label className="label">Tags (separadas por vírgula)</label><Input value={form.tags} onChange={e => setForm({ ...form, tags: e.target.value })} /></div><div><label className="label">URL da imagem</label><Input value={form.image_url} onChange={e => setForm({ ...form, image_url: e.target.value })} /></div></div>
          <div><label className="label">Observações</label><Textarea value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-2 pt-2"><Button variant="outline" onClick={() => setModal(false)}>Cancelar</Button><Button onClick={save}>Salvar</Button></div>
        </div>
      </Modal>
    </div>
  )
}
