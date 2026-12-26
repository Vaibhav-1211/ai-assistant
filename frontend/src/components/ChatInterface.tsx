import { useEffect, useRef } from 'react'
import { Bot, Sparkles } from 'lucide-react'
import { ScrollArea } from '@/components/ui/scroll-area'
import MessageBubble, { ThinkingBubble } from '@/components/MessageBubble'
import type { Message } from '@/types'
import { cn } from '@/lib/utils'

// ─── Example chips shown on empty state ──────────────────────────────────────
const EXAMPLE_CHIPS = [
  { id: 'e1', text: 'Who is Amina Diallo?' },
  {
    id: 'e2',
    text: 'Create a high priority IT ticket for SSO login issue',
  },
  { id: 'e3', text: 'Generate a sales report for Q3' },
  { id: 'e4', text: "What's the remote work policy?" },
]

// ─── Empty State ──────────────────────────────────────────────────────────────
function EmptyState({ onChipClick }: { onChipClick: (text: string) => void }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-8 px-6 py-16 text-center animate-fade-in">
      {/* Icon */}
      <div className="relative">
        <div
          className={cn(
            'flex h-20 w-20 items-center justify-center rounded-2xl',
            'ai-avatar'
          )}
        >
          <Bot className="h-10 w-10 text-accent-foreground" />
        </div>
        <div
          className={cn(
            'absolute -bottom-1 -right-1',
            'flex h-7 w-7 items-center justify-center rounded-full',
            'bg-success border-2 border-background'
          )}
        >
          <Sparkles className="h-3.5 w-3.5 text-success-foreground" />
        </div>
      </div>

      {/* Copy */}
      <div>
        <h2 className="mb-2 text-2xl font-semibold tracking-tight brand-heading">
          Enterprise AI Assistant
        </h2>
        <p className="max-w-sm text-sm text-text-secondary leading-relaxed">
          Ask me anything about your business — I can look up employees, create
          tickets, generate reports, and search company policies.
        </p>
      </div>

      {/* Example chips */}
      <div className="grid w-full max-w-lg grid-cols-1 gap-2 sm:grid-cols-2">
        {EXAMPLE_CHIPS.map((chip) => (
          <button
            key={chip.id}
            onClick={() => onChipClick(chip.text)}
            className={cn(
              'example-chip rounded-xl border border-border',
              'bg-surface-elevated px-4 py-3',
              'text-left text-sm text-text-secondary'
            )}
          >
            <span className="mr-2 text-link">→</span>
            {chip.text}
          </button>
        ))}
      </div>
    </div>
  )
}

// ─── ChatInterface ────────────────────────────────────────────────────────────
interface ChatInterfaceProps {
  messages: Message[]
  loading: boolean
  onChipClick: (text: string) => void
}

export default function ChatInterface({
  messages,
  loading,
  onChipClick,
}: ChatInterfaceProps) {
  const bottomRef = useRef<HTMLDivElement>(null)
  const viewportRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom whenever messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const isEmpty = messages.length === 0 && !loading

  return (
    <div className="relative flex flex-1 flex-col overflow-hidden">
      <ScrollArea className="flex-1">
        <div ref={viewportRef} className="flex flex-col min-h-full">
          {isEmpty ? (
            <EmptyState onChipClick={onChipClick} />
          ) : (
            <div className="flex flex-col gap-5 px-6 py-6">
              {messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))}
              {loading && <ThinkingBubble />}
              <div ref={bottomRef} />
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  )
}
