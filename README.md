# Enterprise AI Assistant

Full-stack AI business assistant for **Cedarline Systems** (fictional demo company), built with **FastAPI**, **Groq** (`openai/gpt-oss-120b`), and **React 19 + TypeScript (Vite)**.

Ask questions in natural language to look up employees, open support tickets, generate KPI reports, or query company policies — with multi-turn session memory and safe Markdown rendering.

---

## Screenshots

| Desktop (Light) | Desktop (Dark) |
|---|---|
| ![Desktop light chat](docs/images/desktop-light-chat.png) | ![Desktop dark chat](docs/images/desktop-dark-chat.png) |

| Empty State (Dark) | Mobile 375px (Light) |
|---|---|
| ![Desktop dark empty state](docs/images/desktop-dark-empty.png) | ![Mobile light chat](docs/images/mobile-light-chat.png) |

---

## Features

- **Two-stage tool orchestration:** A strict JSON intent-classification Groq call detects one or more tools and parameters, runs them sequentially, and passes the results into a second Groq call to synthesize the final answer.
- **Four mock business tools:** `get_employee_info`, `create_ticket`, `generate_report`, and `query_knowledge_base`.
- **Per-session conversation memory:** In-memory sliding window of 20 messages per `session_id`, committed atomically only after a completion succeeds. Unknown session reads do not allocate phantom entries.
- **Safe Markdown & action cards:** Assistant replies render with `react-markdown` and `remark-gfm` (no raw HTML), supporting tables, code blocks, and links. Tool payloads appear inside a collapsible **Actions Taken** JSON card.
- **Responsive light/dark UI:** Follows `prefers-color-scheme` with CSS custom properties, a mobile slide-over sidebar drawer, quick-action templates, example chips, live `/health` status indicator (with `AbortController` cleanup), and non-overlapping toast notifications.
- **Clean error handling:** Pydantic rejects empty, whitespace-only, and oversized (>2000 character) questions with `422`. Upstream `401`, `429` (daily vs. per-minute), `400` (`502`), and `500` errors return safe messages without leaking internal details.

---

## Tech Stack

| Layer | Technologies (installed versions) |
|---|---|
| **Backend** | Python 3.12, FastAPI `0.168.5`, Uvicorn `0.58.0`, Groq SDK `1.7.0`, Pydantic `2.14.4`, `python-dotenv` `1.2.5` |
| **AI Model** | Groq Chat Completions — default `openai/gpt-oss-120b` (configurable via `GROQ_MODEL` / `GROQ_INTENT_MODEL`) |
| **Frontend** | React `19.2.7`, React DOM `19.2.7`, TypeScript `6.0.3`, Vite `8.4.6`, Tailwind CSS `4.3.5` |
| **UI & Utilities** | Radix UI (`scroll-area`, `separator`), `lucide-react` `1.21.0`, `sonner` `2.0.7`, `react-markdown` `10.1.0`, `remark-gfm` `4.0.1`, Axios `1.23.0` |
| **Testing** | `pytest`, `pytest-asyncio`, `httpx` (backend), Playwright (frontend E2E) |

---

## Quick Start

Requires Python 3.12+, Node.js, npm, and a free Groq API key from <https://console.groq.com/keys>.

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # Windows PowerShell: Copy-Item .env.example .env
# Edit backend/.env and set GROQ_API_KEY
uvicorn main:app --reload --port 8000
```

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Backend API runs at `http://localhost:8000` (health check at `http://localhost:8000/health`).

For Windows/Linux-specific notes and alternate ways to start from the repo root, see [docs/SETUP.md](docs/SETUP.md).

---

## Environment Variables

Defined in `backend/.env` (copied from [backend/.env.example](backend/.env.example)):

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | — | Your Groq API key from <https://console.groq.com/keys> |
| `GROQ_MODEL` | No | `openai/gpt-oss-120b` | Model used for Stage 2 answer generation (and Stage 1 unless overridden) |
| `GROQ_INTENT_MODEL` | No | Same as `GROQ_MODEL` | Optional lighter model for Stage 1 JSON intent classification |

Never commit `backend/.env`. The root `.gitignore` ignores `.env` and `.env.*` while keeping `.env.example` tracked.

---

## Running Tests & Builds

```bash
# Backend unit tests (offline, no server or API key needed)
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend/test_tools.py -v

# All backend tests (requires backend running + Groq quota for LLM tests)
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend -v

# Frontend type check and production build
frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit
npm --prefix frontend run build

# Frontend Playwright E2E tests (requires both servers running)
npx --prefix tests/frontend playwright test --config=tests/frontend/playwright.config.ts
```

See [docs/TESTING.md](docs/TESTING.md) for what runs offline vs. what consumes Groq free-tier quota.

---

## Honest Limitations

- **Fictional demo data:** All employees, managers, reports, KPIs, and policies belong to the fictional company **Cedarline Systems** and use `@example.com` addresses only.
- **Mock business tools:** `create_ticket`, `get_employee_info`, `generate_report`, and `query_knowledge_base` operate on in-memory Python dicts and never call external ticketing, HR, or BI systems.
- **Ephemeral memory:** Session history is stored in a Python dictionary inside the backend process; restarting the server clears all conversations.
- **No authentication or authorization:** All endpoints are open with no login, user accounts, or API-key protection between frontend and backend.
- **No streaming:** Responses return as a single HTTP JSON payload after both Groq calls finish.
- **Not deployed:** This project is configured for local development only. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for what hosting it would require.

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — folder structure, Mermaid request flow, two-stage intent classification, tools, memory, and design tradeoffs
- [API Reference](docs/API.md) — every endpoint with request, response, validation, and error examples
- [Setup Guide](docs/SETUP.md) — fresh-clone setup on macOS, Linux, and Windows
- [Testing Guide](docs/TESTING.md) — backend and Playwright suites, mocked vs. live quota usage
- [Troubleshooting](docs/TROUBLESHOOTING.md) — `401`, daily/per-minute `429`, port conflicts, working directory, and preview CORS
- [Deployment Notes](docs/DEPLOYMENT.md) — requirements and considerations for hosting (not currently deployed)
