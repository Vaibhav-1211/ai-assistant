# Deployment Guide (Vercel + Render Free Plan)

> **Status:** Prepared for hosting, **not yet deployed**. No live URLs exist yet.

---

## Architecture

- **Frontend:** Vercel (static Vite build from `frontend/dist/`)
- **Backend:** Render Web Service, Free plan (FastAPI + Uvicorn from `backend/`, Python `3.12.16` pinned via `backend/.python-version`)

---

## 1. Deploy Backend on Render (Free Plan)

Create a new **Web Service** connected to your repository with these exact settings:

| Setting | Value |
|---|---|
| **Runtime** | `Python 3` |
| **Root Directory** | `backend` |
| **Python Version** | `3.12.16` (pinned in `backend/.python-version`) |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| **Health Check Path** | `/health` |
| **Instance Type** | `Free` |

### Backend Environment Variables (Render Dashboard)

| Variable | Recommended Value | Notes |
|---|---|---|
| `GROQ_API_KEY` | *(secret from console.groq.com)* | Mark as secret; never commit |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Default in code if omitted |
| `GROQ_INTENT_MODEL` | `openai/gpt-oss-20b` | Optional: lower quota use for Stage 1 |
| `ALLOWED_ORIGINS` | `https://<your-vercel-app>.vercel.app` | Comma-separated; no wildcard `*`; no trailing slash |
| `RATE_LIMIT_PER_MINUTE` | `5` | Per-visitor cap on `POST /ask` |
| `RATE_LIMIT_PER_DAY` | `30` | Per-visitor daily cap on `POST /ask` |
| `GLOBAL_DAILY_CAP` | `100` | Global daily cap across all visitors |
| `TRUSTED_PROXY_HOPS` | `1` | Reads rightmost IP appended by Render's proxy; ignores spoofed leftmost `X-Forwarded-For` values |
| `MAX_SESSIONS` | `200` | LRU cap on in-memory sessions |
| `PYTHON_VERSION` | `3.12.16` | Optional explicit backup to `backend/.python-version` |

> After deploying Render, copy its `https://<service>.onrender.com` URL for Vercel.

---

## 2. Deploy Frontend on Vercel

Import the same repository in Vercel with these exact settings:

| Setting | Value |
|---|---|
| **Framework Preset** | `Vite` |
| **Root Directory** | `frontend` |
| **Install Command** | `npm install` |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |

### Frontend Environment Variables (Vercel Dashboard)

| Variable | Value |
|---|---|
| `VITE_API_URL` | `https://<service>.onrender.com` *(no trailing slash)* |

Then return to Render and set `ALLOWED_ORIGINS` to your exact Vercel production URL (and optionally comma-separate any preview domain you explicitly trust — never use `*`).

---

## 3. Built-In Hosting Safeguards

- **Quota protection (`backend/rate_limit.py`):** Per-IP sliding-window limits (`5/min`, `30/day`) plus a global daily cap (`100/day`) enforced on `POST /ask` **before** calling Groq. Rejects excess calls with `429` and a `Retry-After` header. IP extraction counts from the right of `X-Forwarded-For` using `TRUSTED_PROXY_HOPS` and validates IP syntax so spoofed client headers are bypassed. Tracked IPs are bounded (`10,000` max).
- **Memory cap (`backend/memory.py`):** Uses an `OrderedDict` capped at `MAX_SESSIONS` (`200` default) with LRU eviction and `20` messages per session.
- **Cold-start handling (`frontend/`):** On initial load, the UI displays **"Waking up the server…"** instead of an offline error while `GET /health` waits up to `75s` (Axios `/ask` timeout is `90s`).
- **Demo notice:** The input bar footer states: *"Demo uses fictional data only — do not enter personal information."*
- **Strict CORS:** `ALLOWED_ORIGINS` strips whitespace/trailing slashes, refuses wildcard `*`, uses explicit methods (`GET`, `POST`, `DELETE`, `OPTIONS`) and header (`Content-Type`), and sets `allow_credentials=False`. Includes `http://localhost:4173` in local defaults.

---

## 4. Honest Limitations on Free Hosting

- **Cold starts:** Render's free tier spins down after inactivity and takes ~50–60s to wake up on the first request.
- **Ephemeral state:** Both session memory (`memory.py`) and rate-limit counters (`rate_limit.py`) live in process memory — they reset on every restart, redeploy, or cold start.
- **No login / auth:** Anyone with the public URL can call the API up to the configured rate limits.
- **Mock data only:** All employees, tickets, reports, and policies are fictional (**Cedarline Systems**, `@example.com`).
- **Single worker:** Keep a single Uvicorn worker while memory and rate limits are in-process; move both to Redis or PostgreSQL before scaling horizontally.

---

## 5. Post-Deploy Verification Checklist

1. `GET https://<service>.onrender.com/health` returns `200` with `{"status": "ok", ...}`.
2. Vercel site loads with green dot + model name in the sidebar footer (amber **"Waking up the server…"** while cold-starting).
3. Send a test chat message and verify **Actions Taken** renders cleanly.
4. Send 6 quick `POST /ask` requests from the same client and confirm the 6th returns `429` with `Retry-After`.
5. Confirm requests from an unlisted origin do not receive an `Access-Control-Allow-Origin` header.
