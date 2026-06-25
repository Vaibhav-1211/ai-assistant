import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors',
  {
    variants: {
      variant: {
        default:
          'border-border-accent bg-accent-muted text-accent-hover',
        success:
          'border-green-800/40 bg-success-muted text-success',
        warning:
          'border-yellow-800/40 bg-yellow-900/20 text-warning',
        error:
          'border-red-800/40 bg-error-muted text-error',
        secondary:
          'border-border bg-surface-elevated text-text-secondary',
        outline:
          'border-border bg-transparent text-text-secondary',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props} />
  )
}

export { Badge, badgeVariants }
