import axios from 'axios'
import type { AskRequest, AskResponse } from '@/types'

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
  timeout: 90_000, // 90s — Groq reasoning models can take time on multi-tool calls
})

// Response interceptor for structured error logging
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const detail = err.response?.data?.detail ?? err.message
    console.error('[API Error]', detail)
    return Promise.reject(new Error(detail ?? 'Request failed'))
  }
)

export async function askQuestion(request: AskRequest): Promise<AskResponse> {
  const { data } = await api.post<AskResponse>('/ask', request)
  return data
}

export async function clearSession(sessionId: string): Promise<void> {
  await api.delete(`/session/${sessionId}`)
}

export async function getHistory(sessionId: string) {
  const { data } = await api.get(`/session/${sessionId}/history`)
  return data
}

export async function checkHealth() {
  const { data } = await api.get('/health')
  return data
}

export default api
