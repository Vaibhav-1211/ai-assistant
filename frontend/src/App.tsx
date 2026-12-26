import { useState, useRef, useCallback, useEffect } from 'react'
import { SendHorizonal, Square, PlusCircle, Cpu, Hash, Menu, X } from 'lucide-react'
import { Toaster } from 'sonner'

import { useChat } from '@/hooks/useChat'
import ChatInterface from '@/components/ChatInterface'
import ActionPanel from '@/components/ActionPanel'
import StatusBadge from '@/components/StatusBadge'
import { Separator } from '@/components/ui/separator'
import { Textarea } from '@/components/ui/textarea'
import { cn, truncateId } from '@/lib/utils'

// ─── Input Bar ────────────────────────────────────────────────────────────────
interface InputBarProps {
  value: string
  onChange: (v: string) => void
  onSend: (v: string) => void
  loading: boolean
}

function InputBar({ value, onChange, onSend, loading }: InputBarProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const MAX_CHARS = 2000
  const showCounter = value.length > 100

  // Auto-resize textarea
  useEffect(() => {
    const ta = textareaRef.current
    if (!ta) return
    ta.style.height = 'auto'
    ta.style.height = `${Math.min(ta.scrollHeight, 120)}px`
  }, [value])

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSend = () => {
    if (value.trim() && !loading && value.length <= MAX_CHARS) {
      onSend(value)
      onChange('')
      if (textareaRef.current) textareaRef.current.style.height = 'auto'
    }
  }

  return (
    <div className="border-t border-border bg-surface/80 backdrop-blur-sm px-4 py-4">
      <div
        className={cn(
          'input-focus-glow flex items-end gap-3 rounded-xl',
          'border border-border bg-surface-elevated px-3 py-2.5',
          'transition-all duration-200'
        )}
      >
        {/* Textarea */}
        <Textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything — create tickets, look up employees, generate reports…"
          disabled={loading}
          maxLength={MAX_CHARS}
          rows={1}
          className={cn(
            'flex-1 border-none bg-transparent p-0',
            'min-h-[24px] max-h-[120px] resize-none',
            'text-[14px] leading-relaxed text-text-primary',
            'placeholder:text-text-muted',
            'focus:border-none focus:ring-0 focus:outline-none',
            'disabled:opacity-60'
          )}
        />

        {/* Send / stop button */}
        <button
          onClick={handleSend}
          disabled={!value.trim() || loading || value.length > MAX_CHARS}
          className="send-btn mb-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-accent-foreground"
          title={loading ? 'Waiting for response…' : 'Send (Enter)'}
        >
          {loading ? (
            <Square className="h-3.5 w-3.5 fill-current" />
          ) : (
            <SendHorizonal className="h-4 w-4" />
          )}
        </button>
      </div>

      {/* Footer row */}
      <div className="mt-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 px-1">
        <p className="text-[10px] text-text-muted">
          Enter to send · Shift+Enter for newline
        </p>
        {showCounter && (
          <p
            className={cn(
              'text-[10px] font-medium tabular-nums',
              value.length > MAX_CHARS * 0.9 ? 'text-warning' : 'text-text-muted'
            )}
          >
            {value.length.toLocaleString()}/{MAX_CHARS.toLocaleString()}
          </p>
        )}
      </div>
      <p className="mt-1 px-1 text-[10px] text-text-muted">
        Demo uses fictional data only — do not enter personal information.
      </p>
    </div>
  )
}

// ─── Sidebar ─────────────────────────────────────────────────────────────────
interface SidebarProps {
  sessionId: string
  messageCount: number
  loading: boolean
  status: import('@/types').AppStatus
  backendStatus: import('@/hooks/useChat').BackendStatus
  modelLabel: string
  mobileOpen: boolean
  onCloseMobile: () => void
  onNewChat: () => void
  onQuickAction: (template: string) => void
}

function Sidebar({
  sessionId,
  messageCount,
  loading,
  status,
  backendStatus,
  modelLabel,
  mobileOpen,
  onCloseMobile,
  onNewChat,
  onQuickAction,
}: SidebarProps) {
  const dotClass =
    backendStatus === 'online'
      ? 'bg-success'
      : backendStatus === 'offline'
        ? 'bg-error'
        : 'bg-warning status-dot-thinking'

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-backdrop md:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}
      <aside
        className={cn(
          'glass h-full w-[280px] flex-shrink-0 flex-col border-r border-border/60',
          mobileOpen
            ? 'fixed inset-y-0 left-0 z-50 flex shadow-2xl md:static md:z-auto md:shadow-none'
            : 'hidden md:flex'
        )}
      >
        {/* Brand */}
        <div className="px-4 pt-5 pb-4">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="flex items-center gap-3">
              <div className="ai-avatar flex h-9 w-9 items-center justify-center rounded-xl">
                <Cpu className="h-5 w-5 text-accent-foreground" />
              </div>
              <div>
                <h1 className="text-sm font-semibold text-text-primary leading-tight">
                  Enterprise
                </h1>
                <p className="text-sm font-medium text-link leading-tight">
                  AI Assistant
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close sidebar"
              className="md:hidden rounded-lg p-1.5 text-text-muted hover:bg-surface-elevated hover:text-text-primary"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* New Chat button */}
          <button
            onClick={() => {
              onNewChat()
              onCloseMobile()
            }}
            disabled={loading}
            className="new-chat-btn w-full flex items-center justify-center gap-2 rounded-lg py-2.5 px-4 text-sm font-medium text-accent-foreground disabled:opacity-50"
          >
            <PlusCircle className="h-4 w-4" />
            New Conversation
          </button>
        </div>

        <Separator />

        {/* Session info */}
        <div className="px-4 py-3">
          <div className="flex items-center justify-between mb-1">
            <p className="text-[10px] font-semibold uppercase tracking-widest text-text-muted">
              Session
            </p>
            <StatusBadge status={status} />
          </div>
          <div className="flex items-center gap-1.5 mt-2 rounded-lg bg-surface-elevated border border-border px-2.5 py-1.5">
            <Hash className="h-3 w-3 text-text-muted flex-shrink-0" />
            <code className="text-[11px] font-mono text-text-secondary truncate">
              {truncateId(sessionId, 16)}
            </code>
          </div>
          <p className="mt-2 text-[11px] text-text-muted">
            {messageCount === 0
              ? 'No messages yet'
              : `${messageCount} message${messageCount !== 1 ? 's' : ''} in this session`}
          </p>
        </div>

        <Separator />

        {/* Quick Actions */}
        <div className="flex-1 overflow-y-auto px-4 py-4">
          <ActionPanel
            onAction={(template) => {
              onQuickAction(template)
              onCloseMobile()
            }}
          />
        </div>

        <Separator />

        {/* Footer */}
        <div className="px-4 py-3">
          <div className="flex items-center gap-2 rounded-lg bg-surface-elevated border border-border px-3 py-2">
            <div className={cn('h-1.5 w-1.5 rounded-full flex-shrink-0', dotClass)} />
            <p className="text-[11px] text-text-muted truncate">
              {backendStatus === 'offline' ? (
                <span className="text-error font-medium">Backend unreachable</span>
              ) : backendStatus === 'waking' ? (
                <span className="text-warning font-medium">Waking up the server…</span>
              ) : (
                <>
                  <span className="text-text-secondary font-medium">{modelLabel}</span>
                  {' · '}Groq
                </>
              )}
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}

// ─── Top Bar ──────────────────────────────────────────────────────────────────
function TopBar({
  sessionId,
  modelLabel,
  onOpenMobile,
}: {
  sessionId: string
  modelLabel: string
  onOpenMobile: () => void
}) {
  return (
    <header
      className={cn(
        'flex h-14 items-center justify-between gap-2',
        'border-b border-border/60 px-4 md:px-6',
        'bg-surface/50 backdrop-blur-sm'
      )}
    >
      <div className="flex items-center gap-2 md:gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobile}
          aria-label="Open menu"
          className="md:hidden rounded-lg p-1.5 text-text-secondary hover:bg-surface-elevated hover:text-text-primary flex-shrink-0"
        >
          <Menu className="h-5 w-5" />
        </button>
        <h2 className="text-sm md:text-base font-semibold text-text-primary truncate">
          Enterprise Assistant
        </h2>
        <span className="hidden sm:inline text-text-muted">·</span>
        <span className="hidden sm:inline rounded-full border border-border-accent bg-accent-muted px-2.5 py-0.5 text-[11px] font-medium text-link truncate">
          {modelLabel}
        </span>
      </div>
      <div className="flex items-center gap-1.5 md:gap-2 flex-shrink-0">
        <Hash className="h-3.5 w-3.5 text-text-muted" />
        <code className="text-[11px] font-mono text-text-muted">
          {truncateId(sessionId, 12)}
        </code>
      </div>
    </header>
  )
}

// ─── App ──────────────────────────────────────────────────────────────────────
export default function App() {
  const {
    messages,
    loading,
    status,
    sendMessage,
    clearChat,
    sessionId,
    backendStatus,
    modelName,
  } = useChat()
  const [inputValue, setInputValue] = useState('')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const modelLabel = modelName
    ? modelName.replace(/\s*\(Groq\)$/i, '')
    : backendStatus === 'offline'
      ? 'Offline'
      : 'Waking…'

  const handleSend = useCallback(
    async (text: string) => {
      if (!text.trim() || loading) return
      setInputValue('')
      await sendMessage(text)
    },
    [loading, sendMessage]
  )

  const handleQuickAction = useCallback((template: string) => {
    setInputValue(template)
  }, [])

  const handleChipClick = useCallback(
    (text: string) => {
      handleSend(text)
    },
    [handleSend]
  )

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background">
      {/* Sidebar */}
      <Sidebar
        sessionId={sessionId}
        messageCount={messages.length}
        loading={loading}
        status={status}
        backendStatus={backendStatus}
        modelLabel={modelLabel}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
        onNewChat={clearChat}
        onQuickAction={handleQuickAction}
      />

      {/* Main area */}
      <main className="flex flex-1 flex-col overflow-hidden min-w-0">
        <TopBar
          sessionId={sessionId}
          modelLabel={modelLabel}
          onOpenMobile={() => setMobileMenuOpen(true)}
        />

        {/* Chat messages */}
        <ChatInterface
          messages={messages}
          loading={loading}
          onChipClick={handleChipClick}
        />

        {/* Input */}
        <InputBar
          value={inputValue}
          onChange={setInputValue}
          onSend={handleSend}
          loading={loading}
        />
      </main>

      {/* Toast notifications — offset below the 56px TopBar so neither header nor input bar is blocked */}
      <Toaster
        position="top-right"
        offset={{ top: 64 }}
        mobileOffset={{ top: 64 }}
        theme="system"
        toastOptions={{
          style: {
            background: 'var(--ds-toaster-bg)',
            border: '1px solid var(--ds-toaster-border)',
            color: 'var(--ds-toaster-fg)',
          },
        }}
      />
    </div>
  )
}
