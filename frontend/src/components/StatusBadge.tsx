import type { AppStatus } from '@/types'
import { cn } from '@/lib/utils'

interface StatusBadgeProps {
  status: AppStatus
  className?: string
}

const CONFIG = {
  ready: {
    dot: 'bg-success',
    text: 'Ready',
    textColor: 'text-success',
  },
  thinking: {
    dot: 'bg-accent status-dot-thinking',
    text: 'Thinking…',
    textColor: 'text-accent',
  },
  error: {
    dot: 'bg-error',
    text: 'Error',
    textColor: 'text-error',
  },
} satisfies Record<AppStatus, { dot: string; text: string; textColor: string }>

export default function StatusBadge({ status, className }: StatusBadgeProps) {
  const cfg = CONFIG[status]

  return (
    <div
      className={cn(
        'inline-flex items-center gap-2 rounded-full px-3 py-1',
        'border border-border bg-surface-elevated',
        className
      )}
    >
      <span className={cn('h-2 w-2 rounded-full flex-shrink-0', cfg.dot)} />
      <span className={cn('text-xs font-medium', cfg.textColor)}>{cfg.text}</span>
    </div>
  )
}
