import { useState, useRef, useCallback, useEffect } from 'react'
import { SendHorizonal, Square, PlusCircle, Cpu, Hash } from 'lucide-react'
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
          className="send-btn mb-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-white"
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
      <div className="mt-2 flex items-center justify-between px-1">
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
    </div>
  )
}

// ─── Sidebar ─────────────────────────────────────────────────────────────────
interface SidebarProps {
  sessionId: string
  messageCount: number
  loading: boolean
  status: import('@/types').AppStatus
  onNewChat: () => void
  onQuickAction: (template: string) => void
}

function Sidebar({
  sessionId,
  messageCount,
  loading,
  status,
  onNewChat,
  onQuickAction,
}: SidebarProps) {
  return (
    <aside
      className={cn(
        'glass flex h-full w-[280px] flex-shrink-0 flex-col',
        'border-r border-border/60'
      )}
    >
      {/* Brand */}
      <div className="px-4 pt-5 pb-4">
        <div className="flex items-center gap-3 mb-4">
          <div className="ai-avatar flex h-9 w-9 items-center justify-center rounded-xl shadow-accent-glow">
            <Cpu className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-text-primary leading-tight">
              Enterprise
            </h1>
            <p className="gradient-text text-sm font-semibold leading-tight">
              AI Assistant
            </p>
          </div>
        </div>

        {/* New Chat button */}
        <button
          onClick={onNewChat}
          disabled={loading}
          className="new-chat-btn w-full flex items-center justify-center gap-2 rounded-lg py-2.5 px-4 text-sm font-medium text-white disabled:opacity-50"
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
        <ActionPanel onAction={onQuickAction} />
      </div>

      <Separator />

      {/* Footer */}
      <div className="px-4 py-3">
        <div className="flex items-center gap-2 rounded-lg bg-surface-elevated border border-border px-3 py-2">
          <div className="h-1.5 w-1.5 rounded-full bg-success flex-shrink-0" />
          <p className="text-[11px] text-text-muted truncate">
            <span className="text-text-secondary font-medium">llama-3.3-70b</span>
            {' · '}Groq
          </p>
        </div>
      </div>
    </aside>
  )
}

// ─── Top Bar ──────────────────────────────────────────────────────────────────
function TopBar({ sessionId }: { sessionId: string }) {
  return (
    <header
      className={cn(
        'flex h-14 items-center justify-between',
        'border-b border-border/60 px-6',
        'bg-surface/50 backdrop-blur-sm'
      )}
    >
      <div className="flex items-center gap-3">
        <h2 className="text-base font-semibold text-text-primary">
          Enterprise Assistant
        </h2>
        <span className="text-text-muted">·</span>
        <span className="rounded-full border border-blue-500/30 bg-blue-500/10 px-2.5 py-0.5 text-[11px] font-medium text-blue-400">
          llama-3.3-70b
        </span>
      </div>
      <div className="flex items-center gap-2">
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
  const { messages, loading, status, sendMessage, clearChat, sessionId } =
    useChat()
  const [inputValue, setInputValue] = useState('')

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
        onNewChat={clearChat}
        onQuickAction={handleQuickAction}
      />

      {/* Main area */}
      <main className="flex flex-1 flex-col overflow-hidden">
        <TopBar sessionId={sessionId} />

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

      {/* Toast notifications */}
      <Toaster
        position="bottom-right"
        theme="dark"
        toastOptions={{
          style: {
            background: '#1C1C28',
            border: '1px solid #2A2A3A',
            color: '#F1F5F9',
          },
        }}
      />
    </div>
  )
}
