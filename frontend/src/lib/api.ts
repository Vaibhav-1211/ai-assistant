import axios from 'axios'
import type { AskRequest, AskResponse } from '@/types'

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL || 'http://localhost:8000'
).replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 90_000, // 90s — covers Render free-tier cold start + Groq reasoning calls
})

// Response interceptor for structured error logging
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (axios.isCancel(err)) {
      return Promise.reject(err)
    }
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

export async function checkHealth(signal?: AbortSignal) {
  const { data } = await api.get('/health', { signal, timeout: 75_000 })
  return data
}

export default api
