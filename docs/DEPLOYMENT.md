# Deployment Notes

> **Status:** This project is **not currently deployed**. It is configured for local development only (`http://localhost:5173` → `http://localhost:8000`).

This document outlines what would be required to host the application safely in a production environment.

---

## 1. Externalize the Frontend API URL

Currently, `frontend/src/lib/api.ts` hardcodes:

```ts
baseURL: 'http://localhost:8000'
```

Before deploying, replace this with a Vite build-time environment variable (e.g. `import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'`) and configure it on the hosting platform.

---

## 2. Configure Production CORS

Currently, `backend/main.py` hardcodes local origins:

```python
allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"]
```

Read allowed origins from an environment variable (e.g. `ALLOWED_ORIGINS=https://your-app.example.com`) and restrict `allow_methods` and `allow_headers` instead of using `"*"` with `allow_credentials=True`.

---

## 3. Replace In-Memory Session Storage

`backend/memory.py` stores conversations in a Python dictionary:
- Data is lost on every deploy, restart, or crash.
- Multiple workers/replicas cannot share session state.
- Memory grows unboundedly over time without TTL eviction.

For production, back `memory.py` with **Redis** (with session TTL) or **PostgreSQL**.

---

## 4. Add Authentication, Authorization & Rate Limiting

Currently, the backend has **no authentication** and **no per-user rate limiting**. Anyone who can reach the API can spend your `GROQ_API_KEY` quota and read/delete any `session_id` if they know or guess it.

Before exposing publicly:
- Add authentication (e.g., JWT, OAuth/SSO, or session cookies) and scope sessions to the authenticated user.
- Add per-IP / per-user rate limiting on `POST /ask`.
- Enforce HTTPS / TLS termination at your reverse proxy or platform edge.

---

## 5. Replace Mock Business Tools

`backend/tools.py` contains hardcoded fictional **Cedarline Systems** data (`@example.com` addresses, mock tickets, static KPIs, and static policies). To use this in a real organization, replace each function body with real service integrations (ticketing, directory, analytics, and docs APIs) using scoped credentials and audit logging.

---

## 6. Secrets, Quota & Reliability

- **Secrets management:** Store `GROQ_API_KEY` in the platform's secret manager — never in the repo, client bundle, or Docker image layers.
- **Groq tier & limits:** Move off the free tier (`100` RPD on `openai/gpt-oss-120b`) or configure a higher-throughput model via `GROQ_MODEL` / `GROQ_INTENT_MODEL`.
- **Observability:** Forward structured backend logs to a log aggregator and monitor `429`, `502`, `500`, and latency metrics.
- **Process runner:** Run FastAPI without `--reload` (e.g., `uvicorn main:app --host 0.0.0.0 --port $PORT` or Gunicorn with Uvicorn workers once session storage is externalized).

---

## 7. Build & Hosting Topology

- **Frontend:** Static build output from `npm run build` (`frontend/dist/`) served over a CDN / static host (e.g., Vercel, Netlify, Cloudflare Pages, or Nginx). Remember SPA fallback routing to `index.html` if routes are added later.
- **Backend:** Containerized or PaaS Python 3.12 service (e.g., Render, Railway, Fly.io, Cloud Run) running `backend/requirements.txt` with `GROQ_API_KEY`, `GROQ_MODEL`, and production `ALLOWED_ORIGINS`.
- **Pin dependencies:** Consider pinning exact versions (or generating a lockfile) in `backend/requirements.txt` for reproducible deploys.
