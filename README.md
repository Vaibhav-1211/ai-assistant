# 🤖 Enterprise AI Assistant

A full-stack AI-powered business assistant built with **FastAPI + Groq (`openai/gpt-oss-120b`) + React 19 / TypeScript (Vite)**.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      FRONTEND (Vite/SWC)                │
│  React 19 · TypeScript · Tailwind CSS v4 · shadcn/ui    │
│                                                         │
│  ┌─────────────┐  ┌───────────────┐  ┌──────────────┐  │
│  │ ActionPanel │  │ ChatInterface │  │MessageBubble │  │
│  │  (sidebar / │  │  (messages,   │  │ (markdown +  │  │
│  │   drawer)   │  │  empty state) │  │ action card) │  │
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
│  │     (Groq)  │  │    Tools (mock business)    │   │  │
│  │  3. Execute │  │  create_ticket()            │   │  │
│  │     tools   │  │  get_employee_info()        │   │  │
│  │  4. Final   │  │  generate_report()          │   │  │
│  │     answer  │  │  query_knowledge_base()     │   │  │
│  │     (Groq)  │  └────────────────────────────┘   │  │
│  └─────────────┘                                    │  │
│                         ▲  ▼                        │  │
│               ┌──────────────────────┐              │  │
│               │       Groq SDK       │              │  │
│               │  openai/gpt-oss-120b │              │  │
│               └──────────────────────┘              │  │
└─────────────────────────────────────────────────────┘  │
```

---

## Setup

### 1. Backend

```bash
cd backend

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Copy and fill in your API key
cp .env.example .env
# Edit .env → set GROQ_API_KEY=gsk_...

# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --port 8000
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

## Getting Your Groq API Key

1. Go to <https://console.groq.com/keys>
2. Sign in to your Groq account
3. Click **"Create API Key"**
4. Copy the key — it starts with `gsk_...`
5. Paste it in `backend/.env` as `GROQ_API_KEY=gsk_...`

---

## Environment Variables

| Variable | Description | Default | Required |
|---|---|---|---|
| `GROQ_API_KEY` | Your Groq API key from console.groq.com | — | Yes |
| `GROQ_MODEL` | Groq model for responses | `openai/gpt-oss-120b` | No |
| `GROQ_INTENT_MODEL` | Optional lighter Groq model for Stage 1 intent classification | Same as `GROQ_MODEL` | No |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check, active session count, and active model |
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
4. Groq synthesizes both results into a structured Markdown response
5. UI shows collapsible "Actions Taken" card with both results

### Test 2 — Ambiguous (Challenging)

**Input:** `"I need a report"`

**Expected flow:**
1. Intent classifier detects `generate_report` but type is unspecified
2. Defaults to `"sales"` report (as stated in `INTENT_SYSTEM` prompt rules)
3. Assistant states the assumption and returns full sales KPIs
4. User can follow up: `"Now show me the engineering one"` — memory preserves context

---

## Engineering Improvements

### 1. Conversation Memory (Per-Session Sliding Window)
Every successful turn persists the user and assistant messages in `memory.py`. A sliding window of 20 messages prevents token bloat while preserving context. Unknown session reads do not create phantom session entries.

### 2. Two-Stage Tool Calling
Rather than keyword-matching user input, the backend makes a lightweight Groq call using a strict JSON schema to classify intent, then executes detected tools sequentially and synthesizes the final response in a second Groq call.

### 3. Mock Business Tools
Four tool functions simulate an enterprise integration layer (`create_ticket`, `get_employee_info`, `generate_report`, `query_knowledge_base`). Swap the function bodies to connect real APIs (Jira, Okta, Salesforce, Confluence).

### 4. Safe Markdown Rendering
Assistant responses render via `react-markdown` + `remark-gfm` with no raw HTML, supporting tables, code blocks, and links safely without XSS exposure.

---

## Tradeoffs

| Decision | Choice | Alternative | Reasoning |
|---|---|---|---|
| **Session storage** | In-memory dict | PostgreSQL / Redis | Fast to build; sufficient for demo. Production: use Redis with TTL |
| **Tool calling** | Two-stage Groq prompt calls | Native function calling API | Explicit control over multi-tool ordering; native tool calling is cleaner at scale |
| **Streaming** | Standard HTTP response | SSE / WebSocket | Simpler architecture; streaming can be added via `StreamingResponse` |
| **Auth** | None | JWT / API keys | Out of scope for demo; add via FastAPI dependency injection |
| **Frontend state** | React hooks (`useChat`) | React Query / Zustand | Simple scope; no extra state library needed |
