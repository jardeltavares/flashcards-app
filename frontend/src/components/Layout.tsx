import { useState, type ReactNode } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { BrainCircuit, LayoutDashboard, Layers3, BookOpenText, GraduationCap, Settings, LogOut, Moon, Sun, Menu, X, ShieldCheck, ChartNoAxesCombined } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { cn } from '../lib/utils'

const nav = [
  { to: '/', label: 'Painel', icon: LayoutDashboard },
  { to: '/decks', label: 'Baralhos', icon: Layers3 },
  { to: '/cards', label: 'Cartões', icon: BookOpenText },
  { to: '/study', label: 'Estudar', icon: GraduationCap },
  { to: '/settings', label: 'Configurações', icon: Settings },
]

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const navGate = useNavigate()
  const [open, setOpen] = useState(false)
  const items = user?.role === 'admin'
    ? [...nav.slice(0, 4), { to: '/admin', label: 'Administração', icon: ShieldCheck }, nav[4]]
    : nav

  const doLogout = async () => { await logout(); navGate('/login') }

  return (
    <div className="min-h-screen bg-muted/30">
      <aside className={cn('fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-card transition-transform md:translate-x-0', open ? 'translate-x-0' : '-translate-x-full')}>
        <div className="flex h-16 items-center gap-2 border-b border-border px-5 font-bold"><BrainCircuit className="text-primary" /> Flashcards</div>
        <nav className="flex-1 space-y-1 p-3">
          {items.map(item => <NavLink key={item.to} to={item.to} end={item.to === '/'} onClick={() => setOpen(false)} className={({ isActive }) => cn('flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition', isActive ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground')}><item.icon size={19} />{item.label}</NavLink>)}
        </nav>
        <div className="border-t border-border p-3">
          <div className="mb-2 flex items-center gap-3 rounded-lg px-3 py-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10 font-bold text-primary">{user?.name?.charAt(0).toUpperCase()}</div>
            <div className="min-w-0"><p className="truncate text-sm font-medium">{user?.name}</p><p className="truncate text-xs text-muted-foreground">{user?.email}</p></div>
          </div>
          <button onClick={doLogout} className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"><LogOut size={19} /> Sair</button>
        </div>
      </aside>
      {open && <div className="fixed inset-0 z-30 bg-black/50 md:hidden" onClick={() => setOpen(false)} />}
      <div className="md:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border bg-background/90 px-4 backdrop-blur md:px-8">
          <button className="md:hidden" onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
          <div className="hidden text-sm text-muted-foreground md:block">{new Date().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })}</div>
          <div className="flex items-center gap-2">
            {user?.role === 'admin' && <Link to="/admin" className="btn-outline !py-1.5 !text-xs"><ChartNoAxesCombined size={15} /> Admin</Link>}
            <button className="btn-ghost" onClick={toggle} title="Alternar tema">{dark ? <Sun size={19} /> : <Moon size={19} />}</button>
          </div>
        </header>
        <main className="mx-auto max-w-7xl p-4 md:p-8">{children}</main>
      </div>
    </div>
  )
}
