# 🤖 Enterprise AI Assistant

A production-quality, full-stack AI-powered business assistant built with **FastAPI + Gemini gemini-1.5-flash + React/TypeScript**.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      FRONTEND (Vite/SWC)                │
│  React 18 · TypeScript · Tailwind CSS · shadcn/ui       │
│                                                         │
│  ┌─────────────┐  ┌───────────────┐  ┌──────────────┐  │
│  │   Sidebar   │  │ ChatInterface │  │  InputBar    │  │
│  │ (sessions,  │  │  (messages,   │  │  (textarea,  │  │
│  │  actions)   │  │  empty state) │  │   send btn)  │  │
│  └─────────────┘  └───────────────┘  └──────────────┘  │
│           │                │                            │
│           └────── useChat hook ────────────────────────►│
└───────────────────────────────────────────────────────┬─┘
                            │ HTTP POST /ask             │
                            ▼                            │
┌─────────────────────────────────────────────────────┐  │
│                   BACKEND (FastAPI)                  │  │
│                                                     │  │
│  ┌─────────────┐  ┌────────────────────────────┐   │  │
│  │  POST /ask  │  │      Memory (in-memory)     │   │  │
│  │             │  │  session_id → [messages]    │   │  │
│  │  1. Load    │  │  (sliding window: 20 msgs)  │   │  │
│  │     history │  └────────────────────────────┘   │  │
│  │  2. Intent  │                                    │  │
│  │     classify│  ┌────────────────────────────┐   │  │
│  │     (Gemini)│  │    Tools (mock business)    │   │  │
│  │  3. Execute │  │  create_ticket()            │   │  │
│  │     tools   │  │  get_employee_info()        │   │  │
│  │  4. Final   │  │  generate_report()          │   │  │
│  │     answer  │  │  query_knowledge_base()     │   │  │
│  │     (Gemini)│  └────────────────────────────┘   │  │
│  └─────────────┘                                    │  │
│                         ▲  ▼                        │  │
│               ┌─────────────────────┐               │  │
│               │   Google Gemini SDK │               │  │
│               │  gemini-2.0-flash   │               │  │
│               └─────────────────────┘               │  │
└─────────────────────────────────────────────────────┘  │
```

---

## Setup

### 1. Backend

```bash
cd backend

# Copy and fill in your API key
cp .env.example .env
# Edit .env → set GEMINI_API_KEY=AIza...

# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload
# Runs at http://localhost:8000
```

### 2. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
# Runs at http://localhost:5173
```

---

## Getting Your Gemini API Key

1. Go to <https://aistudio.google.com/app/apikey>
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy the key — it starts with `AIza...`
5. Paste it in `backend/.env` as `GEMINI_API_KEY=AIza...`

---

## Environment Variables

| Variable | Description | Required |
|---|---|---|
| `GEMINI_API_KEY` | Your Google Gemini API key from aistudio.google.com | ✅ Yes |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check + active session count |
| `POST` | `/ask` | Send a message; returns AI answer + tool results |
| `GET` | `/session/{id}/history` | Retrieve full conversation history |
| `DELETE` | `/session/{id}` | Clear session memory |

### POST /ask

**Request:**
```json
{
  "question": "Look up Sarah Chen and create a critical ticket for her team's outage",
  "session_id": "optional-uuid-string"
}
```

**Response:**
```json
{
  "answer": "I found Sarah Chen in Engineering...",
  "session_id": "uuid",
  "action_taken": "get_employee_info, create_ticket",
  "action_result": {
    "get_employee_info": { "name": "Sarah Chen", "department": "Engineering", ... },
    "create_ticket": { "ticket_id": "TKT-7342", "priority": "critical", ... }
  },
  "tokens_used": 847
}
```

---

## Test Inputs & Expected Behavior

### Test 1 — Multi-tool (Normal)

**Input:** `"Can you look up Sarah Chen and create a high priority ticket for her team's server downtime issue?"`

**Expected flow:**
1. Intent classifier detects two tools: `get_employee_info` + `create_ticket`
2. Employee lookup returns Sarah's full profile (Engineering department)
3. Ticket created with Engineering department, high priority
4. Gemini synthesizes both results into a structured response
5. UI shows collapsible "Actions Taken" card with both results

### Test 2 — Ambiguous (Challenging)

**Input:** `"I need a report"`

**Expected flow:**
1. Intent classifier detects `generate_report` but type is unspecified
2. Defaults to `"sales"` report (as stated in INTENT_SYSTEM prompt rules)
3. Gemini states the assumption: *"You didn't specify a report type, so I've generated a Sales report..."*
4. Returns full sales KPIs
5. User can follow up: `"Now show me the engineering one"` — memory preserves context

---

## Engineering Improvements

### 1. Conversation Memory (Per-Session Sliding Window)
Every request loads the full conversation history for the session from `memory.py`. A sliding window of 20 messages prevents token bloat while preserving relevant context. This means follow-up questions ("what department was she in?") work correctly — Gemini has the prior exchange.

### 2. Two-Stage Tool Calling
Rather than keyword-matching the user input (brittle), the backend makes a **lightweight Gemini call** using a strict JSON schema to classify intent. This gives:
- **Higher accuracy**: Gemini understands natural language nuance
- **Multi-tool support**: Can detect "look up X AND create a ticket"
- **Parameter extraction**: Intelligently pulls title, priority, department from free text

### 3. Mock Business Tools
Four realistic tool functions simulate a real enterprise integration layer. The architecture makes it trivial to swap them for real APIs (Jira, Okta, Salesforce, Confluence) — just replace the function bodies.

---

## Tradeoffs Discussed

| Decision | Choice | Alternative | Reasoning |
|---|---|---|---|
| **Session storage** | In-memory dict | PostgreSQL / Redis | Fast to build; sufficient for demo. Production: use Redis with TTL |
| **Tool calling** | Two-stage Gemini calls | Gemini function calling API | Gives explicit control over multi-tool ordering; function calling would be cleaner at scale |
| **Streaming** | Standard HTTP response | SSE / WebSocket | Simpler architecture; streaming can be added by wrapping in `StreamingResponse` |
| **Auth** | None | JWT / API keys | Out of scope for demo; easily added via FastAPI dependency injection |
| **Frontend state** | useState + custom hook | React Query / Zustand | Simple state; overkill to add a state library for this scope |
