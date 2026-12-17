import { forwardRef, type ButtonHTMLAttributes } from 'react'
import { cn } from '../../lib/utils'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'outline' | 'danger' | 'ghost'; size?: 'sm' | 'md' }

export const Button = forwardRef<HTMLButtonElement, Props>(({ className, variant = 'primary', size = 'md', ...props }, ref) => (
  <button ref={ref} className={cn(variant === 'primary' && 'btn-primary', variant === 'outline' && 'btn-outline', variant === 'danger' && 'btn-danger', variant === 'ghost' && 'inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium hover:bg-muted', size === 'sm' && '!px-3 !py-1.5 !text-xs', className)} {...props} />
))
Button.displayName = 'Button'

