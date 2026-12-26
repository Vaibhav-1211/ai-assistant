import { useState, useCallback, useEffect } from 'react'
import axios from 'axios'
import { v4 as uuidv4 } from 'uuid'
import { toast } from 'sonner'
import { askQuestion, checkHealth, clearSession } from '@/lib/api'
import type { Message, AppStatus } from '@/types'

const ACTION_LABELS: Record<string, string> = {
  create_ticket: 'Ticket Created',
  get_employee_info: 'Employee Lookup',
  generate_report: 'Report Generated',
  query_knowledge_base: 'Policy Retrieved',
}

export type BackendStatus = 'waking' | 'online' | 'offline'

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState<AppStatus>('ready')
  const [sessionId, setSessionId] = useState<string>(() => uuidv4())
  const [backendStatus, setBackendStatus] = useState<BackendStatus>('waking')
  const [modelName, setModelName] = useState<string | null>(null)
  const backendOnline: boolean | null =
    backendStatus === 'online' ? true : backendStatus === 'offline' ? false : null

  useEffect(() => {
    let active = true
    let controller: AbortController | null = null
    const pollHealth = async () => {
      controller?.abort()
      const current = new AbortController()
      controller = current
      try {
        const data = await checkHealth(current.signal)
        if (!active || current.signal.aborted) return
        setBackendStatus('online')
        if (typeof data?.model === 'string') setModelName(data.model)
      } catch (err) {
        if (
          !active ||
          current.signal.aborted ||
          axios.isCancel(err) ||
          (err instanceof Error && (err.name === 'CanceledError' || err.name === 'AbortError'))
        ) {
          return
        }
        setBackendStatus('offline')
      }
    }
    pollHealth()
    const id = window.setInterval(pollHealth, 30_000)
    return () => {
      active = false
      controller?.abort()
      window.clearInterval(id)
    }
  }, [])

  const sendMessage = useCallback(
    async (content: string) => {
      if (!content.trim() || loading) return

      // Optimistic: add user message immediately
      const userMsg: Message = {
        id: uuidv4(),
        role: 'user',
        content: content.trim(),
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, userMsg])
      setLoading(true)
      setStatus('thinking')

      try {
        const response = await askQuestion({
          question: content.trim(),
          session_id: sessionId,
        })

        const aiMsg: Message = {
          id: uuidv4(),
          role: 'assistant',
          content: response.answer,
          timestamp: new Date(),
          action_taken: response.action_taken ?? undefined,
          action_result: response.action_result ?? undefined,
          tokens_used: response.tokens_used ?? undefined,
        }

        setMessages((prev) => [...prev, aiMsg])
        setBackendStatus('online')
        setStatus('ready')

        // Toast notification for successful tool actions
        if (response.action_taken) {
          const actions = response.action_taken.split(',').map((a) => a.trim())
          for (const action of actions) {
            const label = ACTION_LABELS[action] ?? action
            toast.success(label, {
              description: 'Action completed successfully',
              duration: 3500,
            })
          }
        }
      } catch (err) {
        const rawMessage =
          err instanceof Error
            ? err.message
            : 'Failed to get a response. Please check your connection and try again.'
        const isNetworkError =
          rawMessage === 'Network Error' ||
          rawMessage.toLowerCase().includes('timeout') ||
          rawMessage.toLowerCase().includes('failed to fetch')

        if (isNetworkError) setBackendStatus('offline')

        const displayMessage =
          isNetworkError && backendStatus === 'waking'
            ? 'Waking up the server… This can take up to a minute on the free tier. Please try again shortly.'
            : rawMessage

        const errorMsg: Message = {
          id: uuidv4(),
          role: 'error',
          content: displayMessage,
          timestamp: new Date(),
        }
        setMessages((prev) => [...prev, errorMsg])
        setStatus('error')

        toast.error('Request failed', {
          description: isNetworkError
            ? backendStatus === 'waking'
              ? 'The server may still be waking up. Please try again in a moment.'
              : 'Could not reach the backend. Is it running?'
            : rawMessage,
          duration: 5000,
        })
      } finally {
        setLoading(false)
        // Reset error status after a moment
        setTimeout(() => setStatus((s) => (s === 'error' ? 'ready' : s)), 3000)
      }
    },
    [sessionId, loading, backendStatus]
  )

  const clearChat = useCallback(async () => {
    try {
      await clearSession(sessionId)
    } catch {
      // Silently handle — still rotate to a fresh session locally
    }
    setSessionId(uuidv4())
    setMessages([])
    setStatus('ready')
    toast.info('New conversation started')
  }, [sessionId])

  return {
    messages,
    loading,
    status,
    sendMessage,
    clearChat,
    sessionId,
    backendOnline,
    backendStatus,
    modelName,
  }
}
