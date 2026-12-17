import { type ReactNode } from 'react'
import { cn } from '../../lib/utils'

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn('card-surface', className)}>{children}</div>
}

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={onClose}>
      <div className="w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-2xl" onClick={e => e.stopPropagation()}>
        <div className="mb-5 flex items-center justify-between">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button className="text-2xl leading-none text-muted-foreground hover:text-foreground" onClick={onClose}>&times;</button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Badge({ children, color = '#4F46E5' }: { children: ReactNode; color?: string }) {
  return <span className="rounded-full px-2.5 py-1 text-xs font-medium" style={{ background: `${color}1a`, color }}>{children}</span>
}

export function Spinner() {
  return <div className="flex h-full min-h-[200px] items-center justify-center"><div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" /></div>
}

