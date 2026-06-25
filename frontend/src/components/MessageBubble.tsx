import { useState } from 'react'
import { Sparkles, ChevronDown, ChevronUp, Zap } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn, formatTime } from '@/lib/utils'
import type { Message } from '@/types'

// ─── JSON Syntax Highlighter ─────────────────────────────────────────────────
function JsonValue({ value, depth = 0 }: { value: unknown; depth?: number }) {
  if (value === null) return <span className="json-null">null</span>
  if (typeof value === 'boolean')
    return <span className="json-bool">{value.toString()}</span>
  if (typeof value === 'number')
    return <span className="json-num">{value}</span>
  if (typeof value === 'string')
    return <span className="json-str">"{value}"</span>
  if (Array.isArray(value)) {
    if (value.length === 0) return <span className="text-text-secondary">[]</span>
    return (
      <span>
        {'['}
        <div style={{ marginLeft: `${(depth + 1) * 14}px` }}>
          {value.map((item, i) => (
            <div key={i}>
              <JsonValue value={item} depth={depth + 1} />
              {i < value.length - 1 && <span className="text-text-secondary">,</span>}
            </div>
          ))}
        </div>
        {']'}
      </span>
    )
  }
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
    if (entries.length === 0) return <span className="text-text-secondary">{'{}'}</span>
    return (
      <span>
        {'{'}
        <div style={{ marginLeft: `${(depth + 1) * 14}px` }}>
          {entries.map(([k, v], i) => (
            <div key={k}>
              <span className="json-key">"{k}"</span>
              <span className="text-text-secondary">: </span>
              <JsonValue value={v} depth={depth + 1} />
              {i < entries.length - 1 && <span className="text-text-secondary">,</span>}
            </div>
          ))}
        </div>
        {'}'}
      </span>
    )
  }
  return <span>{String(value)}</span>
}

// ─── Action Result Card ───────────────────────────────────────────────────────
function ActionResultCard({
  actionTaken,
  actionResult,
}: {
  actionTaken: string
  actionResult: Record<string, unknown>
}) {
  const [expanded, setExpanded] = useState(false)

  const actions = actionTaken.split(',').map((a) => a.trim())
  const ACTION_LABELS: Record<string, string> = {
    create_ticket: 'Ticket Created',
    get_employee_info: 'Employee Lookup',
    generate_report: 'Report Generated',
    query_knowledge_base: 'Policy Retrieved',
  }

  return (
    <div className="action-card collapsible-enter mt-3 rounded-xl p-3">
      {/* Header */}
      <button
        onClick={() => setExpanded((e) => !e)}
        className="flex w-full items-center justify-between gap-2 text-left"
      >
        <div className="flex items-center gap-2 flex-wrap">
          <Zap className="h-3.5 w-3.5 text-success flex-shrink-0" />
          <span className="text-xs font-semibold text-success">Actions Taken</span>
          <div className="flex gap-1.5 flex-wrap">
            {actions.map((action) => (
              <Badge key={action} variant="success">
                {ACTION_LABELS[action] ?? action}
              </Badge>
            ))}
          </div>
        </div>
        <div className="flex-shrink-0 text-text-muted">
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" />
          )}
        </div>
      </button>

      {/* Collapsible JSON */}
      {expanded && (
        <div className="mt-3 collapsible-enter">
          <pre
            className={cn(
              'overflow-x-auto rounded-lg p-3',
              'bg-background border border-border',
              'font-mono text-[11px] leading-relaxed text-text-secondary'
            )}
          >
            <JsonValue value={actionResult} />
          </pre>
        </div>
      )}
    </div>
  )
}

// ─── Thinking Indicator ───────────────────────────────────────────────────────
function ThinkingBubble() {
  return (
    <div className="flex items-start gap-3 message-enter">
      <div className="ai-avatar flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full shadow-md">
        <Sparkles className="h-4 w-4 text-white" />
      </div>
      <div className="rounded-2xl rounded-tl-sm bg-ai-msg border border-border px-4 py-3 shadow-card">
        <div className="flex items-center gap-1.5 h-4">
          <span className="thinking-dot" />
          <span className="thinking-dot" />
          <span className="thinking-dot" />
        </div>
      </div>
    </div>
  )
}

// ─── Main MessageBubble ───────────────────────────────────────────────────────
interface MessageBubbleProps {
  message: Message
}

export default function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user'
  const isError = message.role === 'error'
  const isAssistant = message.role === 'assistant'

  if (isUser) {
    // User bubble — right aligned
    return (
      <div className="flex justify-end gap-3 message-enter">
        <div className="max-w-[75%]">
          <div
            className={cn(
              'rounded-2xl rounded-tr-sm px-4 py-3',
              'bg-user-msg border border-indigo-900/50',
              'text-sm text-text-primary leading-relaxed shadow-card'
            )}
          >
            {message.content}
          </div>
          <p className="mt-1 text-right text-[10px] text-text-muted">
            {formatTime(message.timestamp)}
          </p>
        </div>
        {/* User avatar */}
        <div
          className={cn(
            'flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full',
            'bg-surface-elevated border border-border text-[11px] font-bold text-text-secondary'
          )}
        >
          You
        </div>
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex items-start gap-3 message-enter">
        <div
          className={cn(
            'flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full',
            'bg-error-muted border border-red-800/40'
          )}
        >
          <span className="text-[11px] font-bold text-error">!</span>
        </div>
        <div className="max-w-[80%]">
          <div
            className={cn(
              'rounded-2xl rounded-tl-sm px-4 py-3',
              'bg-error-muted border border-red-800/40',
              'text-sm text-error leading-relaxed'
            )}
          >
            {message.content}
          </div>
          <p className="mt-1 text-[10px] text-text-muted">
            {formatTime(message.timestamp)}
          </p>
        </div>
      </div>
    )
  }

  // Assistant bubble — left aligned
  return (
    <div className="flex items-start gap-3 message-enter">
      {/* AI avatar */}
      <div className="ai-avatar flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full shadow-md">
        <Sparkles className="h-4 w-4 text-white" />
      </div>

      <div className="max-w-[80%] min-w-0">
        {/* Message content */}
        <div
          className={cn(
            'rounded-2xl rounded-tl-sm px-4 py-3',
            'bg-ai-msg border border-border',
            'text-sm text-text-primary shadow-card'
          )}
        >
          <div
            className="ai-prose whitespace-pre-wrap break-words leading-relaxed"
            dangerouslySetInnerHTML={{
              __html: message.content
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                .replace(/`([^`]+)`/g, '<code>$1</code>')
                .replace(/\n/g, '<br />'),
            }}
          />
        </div>

        {/* Metadata row */}
        <div className="mt-1 flex items-center gap-3">
          <p className="text-[10px] text-text-muted">{formatTime(message.timestamp)}</p>
          {isAssistant && message.tokens_used && (
            <p className="text-[10px] text-text-muted">
              {message.tokens_used.toLocaleString()} tokens
            </p>
          )}
        </div>

        {/* Action result card */}
        {isAssistant && message.action_taken && message.action_result && (
          <ActionResultCard
            actionTaken={message.action_taken}
            actionResult={message.action_result}
          />
        )}
      </div>
    </div>
  )
}

export { ThinkingBubble }
