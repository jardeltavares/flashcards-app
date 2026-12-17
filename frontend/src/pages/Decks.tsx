import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Layers3, Plus, Search, Archive, Copy, Download, Upload, Pencil, Trash2 } from 'lucide-react'
import { api, del, patch, post } from '../lib/api'
import { Badge, Card, Modal, Spinner } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Input, Select, Textarea } from '../components/ui/input'

type Deck = { id: number; name: string; description: string; category: string; color: string; icon: string; archived: boolean; card_count: number; due_count: number; new_count: number; created_at: string }

export default function Decks() {
  const [decks, setDecks] = useState<Deck[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('Todas')
  const [categories, setCategories] = useState<string[]>([])
  const [showArchived, setShowArchived] = useState(false)
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState<Deck | null>(null)
  const [form, setForm] = useState({ name: '', description: '', category: 'Geral', color: '#4F46E5', icon: 'book' })
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    const params = new URLSearchParams({ archived: String(showArchived) })
    if (search) params.set('q', search)
    if (category !== 'Todas') params.set('category', category)
    api<Deck[]>(`/decks?${params}`).then(setDecks).catch(e => setError(e.message)).finally(() => setLoading(false))
  }
  useEffect(() => { load() }, [showArchived, category])
  useEffect(() => { const t = setTimeout(load, 300); return () => clearTimeout(t) }, [search])
  useEffect(() => { api<string[]>('/decks/categories').then(c => setCategories(c)).catch(() => {}) }, [decks.length])

  const openNew = () => { setEditing(null); setForm({ name: '', description: '', category: 'Geral', color: '#4F46E5', icon: 'book' }); setModal(true) }
  const openEdit = (d: Deck) => { setEditing(d); setForm({ name: d.name, description: d.description, category: d.category, color: d.color, icon: d.icon }); setModal(true) }
  const save = async () => {
    setError('')
    try {
      if (editing) await patch(`/decks/${editing.id}`, form)
      else await post('/decks', form)
      setModal(false); load()
    } catch (e: any) { setError(e.message) }
  }
  const action = async (fn: () => Promise<any>) => { try { await fn(); load() } catch (e: any) { setError(e.message) } }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold">Meus baralhos</h1><p className="text-sm text-muted-foreground">Organize seus estudos por categoria</p></div>
        <Button onClick={openNew}><Plus size={18} /> Novo baralho</Button>
      </div>
      {error && <div className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}
      <Card className="flex flex-wrap gap-3">
        <div className="relative min-w-[200px] flex-1"><Search className="absolute left-3 top-2.5 text-muted-foreground" size={18} /><input className="input pl-10" placeholder="Pesquisar baralhos..." value={search} onChange={e => setSearch(e.target.value)} /></div>
        <Select value={category} onChange={e => setCategory(e.target.value)} className="w-auto"><option>Todas</option>{categories.map(c => <option key={c}>{c}</option>)}</Select>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={showArchived} onChange={e => setShowArchived(e.target.checked)} /> Arquivados</label>
      </Card>
      {loading ? <Spinner /> : decks.length === 0 ? <Card className="py-16 text-center"><Layers3 className="mx-auto mb-3 text-muted-foreground" size={40} /><p className="text-muted-foreground">Nenhum baralho encontrado.</p></Card> : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {decks.map(d => <Card key={d.id} className="group relative overflow-hidden">
            <div className="absolute inset-x-0 top-0 h-1" style={{ background: d.color }} />
            <div className="flex items-start justify-between"><div className="rounded-xl p-2.5" style={{ background: `${d.color}1a`, color: d.color }}><Layers3 size={22} /></div><Badge color={d.color}>{d.category}</Badge></div>
            <Link to={`/decks/${d.id}`} className="mt-4 block text-lg font-semibold hover:text-primary">{d.name}</Link>
            <p className="mt-1 line-clamp-2 min-h-[40px] text-sm text-muted-foreground">{d.description || 'Sem descrição'}</p>
            <div className="mt-4 flex gap-4 text-xs text-muted-foreground"><span>{d.card_count} cartões</span><span className="text-orange-500">{d.due_count} para hoje</span><span className="text-indigo-500">{d.new_count} novos</span></div>
            <div className="mt-4 flex flex-wrap gap-1 border-t border-border pt-3">
              <Button variant="ghost" size="sm" title="Editar" onClick={() => openEdit(d)}><Pencil size={15} /></Button>
              <Button variant="ghost" size="sm" title="Duplicar" onClick={() => action(() => post(`/decks/${d.id}/duplicate`, {}))}><Copy size={15} /></Button>
              <a className="btn-ghost !px-3 !py-1.5 !text-xs" href={`/api/decks/${d.id}/export?format=json`} title="Exportar"><Download size={15} /></a>
              <Button variant="ghost" size="sm" title="Arquivar" onClick={() => action(() => patch(`/decks/${d.id}/archive?archived=${!d.archived}`, {}))}><Archive size={15} /></Button>
              <Button variant="ghost" size="sm" title="Excluir" onClick={() => confirm('Excluir este baralho e todos os cartões?') && action(() => del(`/decks/${d.id}`))}><Trash2 size={15} className="text-destructive" /></Button>
            </div>
          </Card>)}
        </div>
      )}
      <Card>
        <h2 className="mb-3 font-semibold">Importar baralho</h2>
        <div className="flex flex-wrap items-center gap-3"><Input className="max-w-xs" id="imp-name" placeholder="Nome do baralho" /><Input type="file" accept=".json,.csv" className="max-w-xs" id="imp-file" /><Button variant="outline" onClick={async () => {
          const name = (document.getElementById('imp-name') as HTMLInputElement).value
          const file = (document.getElementById('imp-file') as HTMLInputElement).files?.[0]
          if (!name || !file) { setError('Informe o nome e selecione um arquivo'); return }
          const format = file.name.endsWith('.csv') ? 'csv' : 'json'
          const text = await file.text()
          const res = await fetch(`/api/decks/import?name=${encodeURIComponent(name)}&format=${format}`, { method: 'POST', headers: { 'Content-Type': format === 'json' ? 'application/json' : 'text/csv', Authorization: `Bearer ${JSON.parse(localStorage.getItem('fc_tokens') || '{}').access_token}` }, body: text })
          if (res.ok) load(); else setError('Falha na importação')
        }}><Upload size={16} /> Importar</Button></div>
      </Card>
      <Modal open={modal} onClose={() => setModal(false)} title={editing ? 'Editar baralho' : 'Novo baralho'}>
        <div className="space-y-3">
          <div><label className="label">Nome</label><Input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></div>
          <div><label className="label">Descrição</label><Textarea value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-3"><div><label className="label">Categoria</label><Input value={form.category} onChange={e => setForm({ ...form, category: e.target.value })} /></div><div><label className="label">Cor</label><input type="color" className="h-10 w-full cursor-pointer rounded-lg border" value={form.color} onChange={e => setForm({ ...form, color: e.target.value })} /></div></div>
          <div className="flex justify-end gap-2 pt-2"><Button variant="outline" onClick={() => setModal(false)}>Cancelar</Button><Button onClick={save}>Salvar</Button></div>
        </div>
      </Modal>
    </div>
  )
}
