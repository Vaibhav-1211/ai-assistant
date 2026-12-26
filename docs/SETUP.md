# Setup Guide

Step-by-step instructions to run the Enterprise AI Assistant from a fresh clone on **macOS**, **Linux**, and **Windows**.

---

## Prerequisites

- **Git**
- **Python 3.12+** (tested on Python `3.12.16`) with `venv` and `pip`
- **Node.js & npm** (tested on Node `v26.14.0`, npm `11.21.3`; Vite 8 requires Node `^20.19.0 || >=22.12.0`)
- **Groq API key** — create one free at <https://console.groq.com/keys> (starts with `gsk_...`)

Verify installed versions:

```bash
python3 --version   # Windows: python --version
node --version
npm --version
```

---

## 1. Clone the Repository

```bash
git clone <your-repo-url>
cd ai-assistant
```

---

## 2. Backend Setup

### macOS / Linux

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Windows (PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

> If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke executables directly via `.venv\Scripts\uvicorn.exe`.

### Windows (Command Prompt)

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env
```

### Configure Environment Variables

Open `backend/.env` and set your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
# Optional: lighter model for Stage 1 intent classification
# GROQ_INTENT_MODEL=openai/gpt-oss-20b
```

`GROQ_MODEL` defaults to `openai/gpt-oss-120b` in code if omitted. `GROQ_INTENT_MODEL` defaults to `GROQ_MODEL` if omitted.

### Start the Backend

From inside `backend/` (with `.venv` activated):

```bash
uvicorn main:app --reload --port 8000
```

Or from the repository root without activating the venv:

- **macOS / Linux:** `backend/.venv/bin/uvicorn main:app --reload --app-dir backend --port 8000`
- **Windows:** `backend\.venv\Scripts\uvicorn.exe main:app --reload --app-dir backend --port 8000`

Confirm it responds at `http://localhost:8000/health` (should return `{"status":"ok",...}`).

---

## 3. Frontend Setup

Open a **second terminal** at the repository root:

```bash
cd frontend
npm install
npm run dev
```

Or from the repository root:

```bash
npm --prefix frontend run dev
```

Open `http://localhost:5173`.

The frontend points directly to `http://localhost:8000` (configured in `frontend/src/lib/api.ts`). No Vite proxy is used.

---

## 4. Production Build Check

```bash
# Type check
cd frontend
npx tsc --noEmit

# Production build (outputs to frontend/dist/)
npm run build
```

> Note: `npm run preview` serves `frontend/dist/` on `http://localhost:4173`, which is not currently in `allow_origins` in `backend/main.py`. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md#cors-error-on-the-preview-port-4173).

---

## 5. First Smoke Check

1. Confirm the sidebar footer shows a green dot and your active model name (e.g., `openai/gpt-oss-120b · Groq`).
2. Click the example chip **Who is Amina Diallo?**.
3. Verify the assistant replies with a formatted table and a collapsible **Actions Taken** card showing **Employee Lookup**.
4. Click **New Conversation** and verify the session ID in the header and sidebar rotates to a new value.

---

## Git Safety Checklist

The root `.gitignore` ignores:
- `backend/.env` (and any `.env.*` except `.env.example`)
- `.venv/`, `venv/`, `__pycache__/`, `*.py[cod]`
- `node_modules/`, `dist/`, `dist-ssr/`, `build/`
- `test-results/`, `playwright-report/`

Never commit `backend/.env` or paste your API key into source files, issues, or chat logs.
