# Architecture

This document describes how the Enterprise AI Assistant is structured and how requests move from the browser through FastAPI to Groq and back.

---

## Folder Structure

```text
ai-assistant/
├── .gitignore
├── README.md
├── backend/
│   ├── .env.example        # Environment variable template
│   ├── main.py             # FastAPI app, CORS, middleware, Groq orchestration, routes
│   ├── memory.py           # In-memory sliding-window session store
│   ├── models.py           # Pydantic request/response schemas and validators
│   ├── requirements.txt    # Python runtime dependencies
│   └── tools.py            # Four mock business tool functions
├── frontend/
│   ├── index.html          # Entry HTML, fonts, theme-color metas, inline SVG favicon
│   ├── package.json        # Scripts and frontend dependencies
│   ├── postcss.config.js   # PostCSS config (@tailwindcss/postcss, autoprefixer)
│   ├── tsconfig.json       # TypeScript configuration
│   ├── vite.config.ts      # Vite config (port 5173, @ alias → src/)
│   └── src/
│       ├── main.tsx        # React root wrapped in StrictMode
│       ├── index.css       # Light/dark CSS variables, Tailwind v4 @theme, prose styles
│       ├── App.tsx         # Layout, Sidebar/mobile drawer, TopBar, InputBar, Toaster
│       ├── hooks/
│       │   └── useChat.ts  # Messages, sessionId rotation, /health polling + AbortController
│       ├── lib/
│       │   ├── api.ts      # Axios client targeting http://localhost:8000
│       │   └── utils.ts    # cn() class helper, formatTime(), truncateId()
│       ├── types/
│       │   └── index.ts    # TypeScript interfaces for messages and API payloads
│       └── components/
│           ├── ActionPanel.tsx    # Sidebar quick-action prompt templates
│           ├── ChatInterface.tsx  # Empty state, example chips, message list
│           ├── MessageBubble.tsx  # Bubbles, safe GFM Markdown, collapsible JSON card
│           ├── StatusBadge.tsx    # Ready / Thinking… / Error pill
│           └── ui/                # badge, scroll-area, separator, textarea
├── tests/
│   ├── pytest.ini
│   ├── requirements-test.txt
│   ├── run_tests.sh
│   ├── README_TESTS.md
│   ├── backend/            # Unit and integration pytest modules
│   └── frontend/           # Playwright E2E specs and config
└── docs/
    ├── images/             # Current UI screenshots
    └── *.md                # Project documentation
```

---

## Request Flow (`POST /ask`)

```mermaid
sequenceDiagram
    participant UI as "React Frontend (useChat)"
    participant API as "FastAPI (backend/main.py)"
    participant Mem as "memory.py (in-memory)"
    participant Groq1 as "Groq Stage 1 (Intent)"
    participant Tools as "tools.py (Mock Tools)"
    participant Groq2 as "Groq Stage 2 (Answer)"

    UI->>API: "POST /ask { question, session_id }"
    API->>API: "Validate AskRequest via Pydantic (strip, 1..2000 chars)"
    API->>Mem: "get_history(session_id)"
    Mem-->>API: "prior_history (up to 20 messages)"
    API->>Groq1: "chat.completions.create (INTENT_SYSTEM, temp=0, max_tokens=1024)"
    Groq1-->>API: "JSON { tools: [{ tool, params }] }"
    loop "For each detected tool in order"
        API->>Tools: "_dispatch_tool(tool_name, params)"
        Tools-->>API: "Mock result dict/string"
    end
    API->>Groq2: "chat.completions.create (SYSTEM_PROMPT + history + tool results, max_tokens=2048)"
    Groq2-->>API: "Final Markdown answer + usage.total_tokens"
    API->>Mem: "add_message(user) & add_message(assistant)"
    API-->>UI: "200 AskResponse { answer, session_id, action_taken, action_result, tokens_used }"
    UI->>UI: "Render Markdown (react-markdown + remark-gfm) and Actions Taken card"
```

---

## Two-Stage Intent Classification

Instead of keyword matching or native parallel function calling, the backend uses two sequential Groq Chat Completions calls:

1. **Stage 1 — Intent classifier (`GROQ_INTENT_MODEL`, defaults to `GROQ_MODEL`):**
   - Uses `INTENT_SYSTEM` with `temperature=0` and `max_tokens=1024` (higher limit accounts for reasoning tokens on `openai/gpt-oss-120b`).
   - Returns JSON matching `{"tools": [{"tool": "<name>", "params": {...}}]}` — empty list if no tool is needed.
   - Strips accidental markdown code fences before `json.loads`.
   - If Stage 1 fails or returns invalid JSON, the backend logs the exception type and proceeds without tools so general chat still responds.
2. **Stage 2 — Final answer (`GROQ_MODEL`, default `openai/gpt-oss-120b`):**
   - Receives `SYSTEM_PROMPT`, prior conversation turns, and the current user question with any `[TOOL EXECUTION RESULTS]` block appended.
   - Uses `temperature=0.7` and `max_tokens=2048`.
   - Guards `choice.message.content or ""` against `None`.
   - Maps Groq exceptions cleanly: `RateLimitError` → `429`, `AuthenticationError` → `401`, `BadRequestError` → `502`, unexpected errors → `500` (without exposing raw exception strings).

---

## Mock Business Tools (`backend/tools.py`)

All four tools are plain Python functions operating on static in-memory dictionaries:

| Tool | Parameters | Returns |
|---|---|---|
| `create_ticket` | `title`, `priority` (`low` \| `medium` \| `high` \| `critical`; invalid values coerce to `medium`), `department` | Ticket dict with random `TKT-XXXX` ID, `status: "open"`, `assigned_to: "On-Call Team"`, timestamps, and `sla_breach_risk` |
| `get_employee_info` | `name` (exact or partial case-insensitive match) | Employee dict (`name`, `department`, `title`, `email`, `manager`, `location`, `hire_date`, `team_size`, `slack_handle`) or an error dict with suggestions |
| `generate_report` | `report_type` (`sales` \| `support` \| `hr` \| `engineering`; unknown falls back to general overview), `date_range` | Report dict with `type`, `date_range`, `generated_at`, `generated_by`, `summary`, and `kpis` |
| `query_knowledge_base` | `topic` (exact or keyword match across `leave policy`, `expense policy`, `remote work`, `onboarding`, `performance review`) | Plain policy string or a fallback help message mentioning `hr@example.com` |

All demo people, Cedarline Systems policies, report figures, and `@example.com` addresses are fictional.

---

## Session Memory (`backend/memory.py`)

- Backed by a module-level dictionary mapping `session_id` → list of `{"role", "content"}` dicts.
- Enforces `MAX_MESSAGES = 20` per session as a sliding window.
- `get_history(session_id)` uses `_store.get(session_id, [])` so reading an unknown session ID never creates an empty entry or inflates `active_sessions`.
- `clear_session(session_id)` uses `_store.pop(session_id, None)` to remove the key completely.
- `POST /ask` persists both the user and assistant messages **only after Stage 2 succeeds**, preventing orphan user messages when Groq returns an error.
- **Limitation:** Because memory lives in Python process memory, restarting the server loses all conversations and it cannot be shared across multiple worker processes.

---

## Frontend Architecture

- **Single hook state (`useChat.ts`):** Manages messages, loading flag, status pill (`ready` / `thinking` / `error`), `sessionId`, `backendOnline`, and `modelName`.
- **Health polling:** Calls `GET /health` on mount and every 30 seconds using an `AbortController` signal. Cleanup aborts any in-flight request so React `StrictMode`'s dev double-mount does not mark the backend offline or show an error toast.
- **Session reset:** Clicking **New Conversation** calls `DELETE /session/{id}` (best-effort) and immediately rotates to a new UUIDv4 locally.
- **Safe Markdown:** `MessageBubble.tsx` renders assistant replies through `react-markdown` with `remark-gfm` and no raw HTML plugin, preventing XSS while supporting GFM tables, lists, links, and code blocks.
- **Responsive drawer:** Below the `md` breakpoint, the 280px sidebar becomes a slide-over drawer toggled from `TopBar`. `ScrollArea` constrains its inner Radix wrapper to `block` so wide tables and expanded JSON blocks scroll horizontally inside their containers instead of clipping narrow viewports.
- **Theme system:** CSS variables in `frontend/src/index.css` adapt automatically to `prefers-color-scheme` (light and dark) using a single blue accent (`#0071e3`) and zero gradients or glows.

---

## Design Decisions & Tradeoffs

| Decision | Choice | Alternative | Tradeoff |
|---|---|---|---|
| **Session storage** | In-memory Python dict | Redis / PostgreSQL | Zero infrastructure for local dev; lost on restart and not multi-worker safe |
| **Tool calling** | Two-stage prompt-based JSON classifier | Native tool/function calling | Explicit sequential multi-tool ordering and easy fallback; consumes 2 API calls per turn |
| **Response delivery** | Standard HTTP JSON | SSE / WebSocket streaming | Simple client/server contract; slower perceived latency while waiting for both calls |
| **Auth** | None | JWT / OAuth / API gateway | Minimal friction locally; unsuitable for public hosting without adding auth |
| **State management** | React hooks (`useChat`) | Zustand / React Query | Small dependency surface; sufficient for single-chat UI |
| **Markdown rendering** | `react-markdown` + `remark-gfm` | Raw HTML regex replacement | Eliminates XSS and renders GFM tables cleanly; adds bundle size (~520 kB JS total) |
