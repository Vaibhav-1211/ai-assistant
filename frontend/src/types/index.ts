export interface Message {
  id: string
  role: 'user' | 'assistant' | 'error'
  content: string
  timestamp: Date
  action_taken?: string
  action_result?: Record<string, unknown> | null
  tokens_used?: number
}

export interface AskRequest {
  question: string
  session_id: string
}

export interface AskResponse {
  answer: string
  session_id: string
  action_taken?: string | null
  action_result?: Record<string, unknown> | null
  tokens_used?: number | null
}

export type AppStatus = 'ready' | 'thinking' | 'error'
