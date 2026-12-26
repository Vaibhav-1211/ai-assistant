# Troubleshooting

Common local development issues, why they happen, and how to fix them.

---

## `401 Invalid GROQ_API_KEY`

**Symptom:**
`POST /ask` returns HTTP `401`:

```json
{"detail": "Invalid GROQ_API_KEY. Check your backend/.env file."}
```

**Causes & fixes:**
1. **Old or revoked key in `backend/.env`:** Generate a new key at <https://console.groq.com/keys>, save it to `backend/.env` as `GROQ_API_KEY=gsk_...` (no quotes or extra spaces), and restart `uvicorn`.
2. **Backend not restarted after editing `.env`:** `load_dotenv()` runs once at process startup. Stop and restart `uvicorn` after saving `backend/.env`.
3. **Shell environment variable overriding `.env`:** By default `load_dotenv()` does not override an already-exported `GROQ_API_KEY` in your shell. Check with `echo "${GROQ_API_KEY:+SET}"` (safe — does not print the key) or `unset GROQ_API_KEY`.
4. **File not saved:** Confirm the editor tab for `backend/.env` has no unsaved indicator.

---

## `429 Rate Limit Reached` (Daily vs. Per-Minute)

**Symptom:**
`POST /ask` returns HTTP `429` with one of:
- `"Daily AI request limit reached. Please wait and retry later."` — `x-ratelimit-remaining-requests` hit `0` (free-tier `openai/gpt-oss-120b` enforces a `100` requests/day cap; each chat turn uses **2** requests).
- `"Rate limit reached. Please retry in about N seconds."` — per-minute token or request limit (TPM/RPM). The `groq` SDK also auto-retries short `429` responses, which can make requests take ~6–13 seconds.

**Fixes:**
- Wait for the window to reset (seconds for TPM/RPM; up to 24h rolling window for RPD).
- Lower Stage 1 quota usage by setting `GROQ_INTENT_MODEL=openai/gpt-oss-20b` in `backend/.env` (if available on your account).
- Mock Groq during automated tests and UI development (see [TESTING.md](TESTING.md#3-mocking-groq-for-integration-tests)).
- Upgrade your Groq plan at <https://console.groq.com/settings/billing> if you need higher daily limits.

---

## Port Already in Use (`8000` or `5173`)

**Symptom:**
- Backend: `ERROR: [Errno 48] error while attempting to bind on address ('127.0.0.1', 8000): address already in use`
- Frontend: `Error: Found another Vite dev process for this project at http://localhost:5173/` or Vite picks another port (`5174`).

**Fixes:**

Find what is holding the port:

```bash
# macOS / Linux
lsof -i :8000
lsof -i :5173

# Windows PowerShell
netstat -ano | findstr :8000
netstat -ano | findstr :5173
```

Stop the existing process (or restart it in place). Note: if Vite starts on a port other than `5173`, backend CORS will block it because `allow_origins` only includes `5173`, `3000`, and `127.0.0.1:5173`.

---

## Wrong Working Directory

**Symptoms:**
- Backend: `ERROR: Error loading ASGI app. Could not import module "main".`
- Backend: `RuntimeError: GROQ_API_KEY not set.`
- Frontend: `npm error Could not read package.json`

**Fixes:**
- Run backend from `backend/`:
  ```bash
  cd backend && uvicorn main:app --reload --port 8000
  ```
  Or from the repo root with `--app-dir`:
  ```bash
  backend/.venv/bin/uvicorn main:app --reload --app-dir backend --port 8000
  ```
- Run frontend from `frontend/` (or pass `--prefix frontend` from the repo root):
  ```bash
  npm --prefix frontend run dev
  ```
- Run backend tests from the repo root with `-c tests/pytest.ini` (see [TESTING.md](TESTING.md)).

---

## CORS Error on the Preview Port (`4173`)

**Symptom:**
When running `npm run preview` (`http://localhost:4173`), browser console reports:

```text
Access to XMLHttpRequest at 'http://localhost:8000/health' from origin 'http://localhost:4173' has been blocked by CORS policy
```

**Cause:**
`allow_origins` in `backend/main.py` only permits:
- `http://localhost:5173`
- `http://localhost:3000`
- `http://127.0.0.1:5173`

It intentionally does not include `http://localhost:4173` (Vite's default preview port).

**Fixes:**
- Use `npm run dev` on `http://localhost:5173` during development, **or**
- Preview on an allowed port: `npm --prefix frontend run preview -- --port 5173` (when the dev server is stopped), **or**
- Add `"http://localhost:4173"` to `allow_origins` in `backend/main.py` if you regularly test the production build against your local backend.

---

## `502 The AI model rejected the request`

**Cause:**
Groq returned an upstream HTTP `400 Bad Request` (`BadRequestError`), which can happen intermittently with reasoning models on edge-case inputs or unsupported parameters. The backend returns `502` without leaking raw upstream details and does not save an orphan user message to memory.

**Fixes:**
- Retry the request.
- Check the backend terminal log for the warning `Groq rejected request (400): ...`.
- Verify `GROQ_MODEL` is active for your account (e.g., `openai/gpt-oss-120b`).

---

## Backend Shows `Backend unreachable` in Sidebar Footer

**Cause:**
The frontend's 30-second `/health` poll failed to reach `http://localhost:8000/health` (network error or timeout).

**Fixes:**
1. Confirm the backend is running: `curl http://localhost:8000/health`.
2. Confirm you are accessing the frontend via `http://localhost:5173` or `http://127.0.0.1:5173` (not `4173` or another port).
3. Wait up to 30 seconds or refresh the page once the backend is back up.
