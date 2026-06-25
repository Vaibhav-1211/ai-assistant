import {
  Ticket,
  Users,
  BarChart3,
  BookOpen,
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface QuickAction {
  id: string
  icon: React.FC<{ className?: string }>
  label: string
  sublabel: string
  template: string
}

const QUICK_ACTIONS: QuickAction[] = [
  {
    id: 'ticket',
    icon: Ticket,
    label: 'Create Ticket',
    sublabel: 'Open a new issue',
    template: 'Create a high priority IT ticket for VPN connectivity issue affecting the Engineering team',
  },
  {
    id: 'employee',
    icon: Users,
    label: 'Employee Lookup',
    sublabel: 'Find team member',
    template: 'Look up Priya Sharma',
  },
  {
    id: 'report',
    icon: BarChart3,
    label: 'Generate Report',
    sublabel: 'Business analytics',
    template: 'Generate an engineering metrics report for the last 30 days',
  },
  {
    id: 'policy',
    icon: BookOpen,
    label: 'Search Policies',
    sublabel: 'HR & company docs',
    template: "What is the company's remote work policy?",
  },
]

interface ActionPanelProps {
  onAction: (template: string) => void
}

export default function ActionPanel({ onAction }: ActionPanelProps) {
  return (
    <div className="space-y-1.5">
      <p className="mb-3 px-1 text-[10px] font-semibold uppercase tracking-widest text-text-muted">
        Quick Actions
      </p>
      {QUICK_ACTIONS.map((action) => (
        <button
          key={action.id}
          onClick={() => onAction(action.template)}
          className={cn(
            'quick-action-btn w-full flex items-center gap-3 rounded-lg',
            'border border-transparent px-3 py-2.5',
            'text-left text-text-secondary'
          )}
        >
          <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-md bg-surface-elevated">
            <action.icon className="qa-icon h-4 w-4 text-text-muted transition-colors" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-[13px] font-medium text-text-primary leading-tight">
              {action.label}
            </p>
            <p className="truncate text-[11px] text-text-muted leading-tight mt-0.5">
              {action.sublabel}
            </p>
          </div>
        </button>
      ))}
    </div>
  )
}
