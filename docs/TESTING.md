# Testing Guide

The test suite lives under `tests/` and contains **87 backend pytest tests** and **39 frontend Playwright E2E tests** (`126` total).

---

## Installing Test Dependencies

### Backend (`pytest`)

Install into `backend/.venv`:

```bash
backend/.venv/bin/pip install pytest pytest-asyncio httpx
```

*(Note: `httpx` is already installed as a transitive dependency of `groq`.)*

You can also install from `tests/requirements-test.txt` (`pytest`, `pytest-asyncio`, `httpx`, `playwright`, `pytest-playwright`) if you plan to use Python Playwright tooling, though the existing frontend specs are TypeScript (`@playwright/test`).

### Frontend (`@playwright/test`)

Playwright specs live in `tests/frontend/` and require `@playwright/test` plus a Chromium browser binary:

```bash
cd tests/frontend
npm install -D @playwright/test
npx playwright install chromium
```

---

## Test Inventory: Offline / Mocked vs. Live Groq Quota

Groq's free tier on `openai/gpt-oss-120b` enforces a tight **requests per day (RPD)** limit (observed `100` requests/day). Because each `POST /ask` call makes **2** Groq API calls (Stage 1 intent + Stage 2 final answer), running the entire unmocked test suite at once can exhaust a day's free quota.

### Backend (`tests/backend/`) — 87 tests

| File | Tests | Requires Server? | Uses Groq Quota? | What It Covers |
|---|---:|---|---|---|
| `test_tools.py` | 38 | No (offline unit tests) | **No** | Directly imports `backend/tools.py` and tests all 4 tools |
| `test_health.py` | 5 | Yes (`:8000`) | **No** | `GET /health` status, timestamp, model, session count, latency |
| `test_validation.py` | 12 | Yes (`:8000`) | Partial (7 offline `422`, 5 live LLM) | Empty, whitespace, missing, >2000-char, bad JSON, null, numeric, unicode, special chars |
| `test_error_handling.py` | 9 | Yes (`:8000`) | Partial (4 offline, 5 live LLM) | Idempotent `DELETE`, unknown `GET /history`, structure, rapid-fire, multi-session |
| `test_ask_endpoint.py` | 19 | Yes (`:8000`) | **Yes** (~38 Groq calls) | `POST /ask` contract, auto `session_id`, all 4 tools |
| `test_memory.py` | 4 | Yes (`:8000`) | **Yes** (~14 Groq calls) | Multi-turn context, `/history`, `DELETE` clearing, session isolation |

### Frontend (`tests/frontend/`) — 39 tests

| File | Tests | Non-LLM Specs | Live LLM Specs | What It Covers |
|---|---:|---:|---:|---|
| `chat.spec.ts` | 14 | 12 | 2 | Page load, chips, quick actions, model badge, Enter submit, input clear, empty guard |
| `actions.spec.ts` | 13 | 4 | 9 | Quick-action prefills (offline); tool badges, `TKT-` IDs, collapsible JSON card (LLM) |
| `error.spec.ts` | 8 | 4 | 4 | `Shift+Enter`, char counter, empty send, XSS guard; nonsense/recovery/unicode (LLM) |
| `memory.spec.ts` | 4 | 1 | 3 | `New Conversation` reset (offline); multi-turn memory and session isolation (LLM) |

*(`tests/frontend/playwright.config.ts` sets `headless: false`, `workers: 1`, and `retries: 1`. Run with a headless override in CI.)*

---

## Running Tests Safely Without Burning Quota

### 1. Backend unit tests (0 Groq calls, no server required)

```bash
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend/test_tools.py -v
```

### 2. Zero-LLM live backend tests (0 Groq calls, backend running)

```bash
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend/test_health.py -v
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend/test_validation.py \
  -k "not max_length_accepted and not nonsense and not special_characters and not unicode and not very_short" -v
backend/.venv/bin/pytest -c tests/pytest.ini tests/backend/test_error_handling.py \
  -k "delete_nonexistent or get_history_nonexistent or has_session_id or has_status_cleared" -v
```

### 3. Mocking Groq for integration tests

To run `test_ask_endpoint.py`, `test_memory.py`, and the LLM cases in `test_validation.py` / `test_error_handling.py` without hitting Groq:
- Patch `main.client.chat.completions.create` with `unittest.mock.patch` returning fake completion objects (`choices[0].message.content`, `usage.total_tokens`).
- Wrap `main.app` with FastAPI's `TestClient` (and redirect `httpx.Client(base_url="http://localhost:8000")` to it inside the test runner).
- For Playwright UI checks, intercept `**/health`, `**/ask`, and `**/session/**` via `page.route(...)` to return deterministic JSON responses.

### 4. Non-LLM Playwright tests (0 Groq calls, frontend running)

```bash
npx --prefix tests/frontend playwright test \
  --config=tests/frontend/playwright.config.ts \
  --grep "App loads|Input textarea is visible|Send button is visible|New Conversation button is visible|All four example chips|Model badge shows|Session label|All four quick action|Clicking an example chip|Typing a message and pressing Enter|Input clears after sending|Send button is disabled|quick action prefills|Shift\+Enter|Character counter|Sending an empty message|XSS-like|New Conversation button resets"
```

### 5. Full live suite (uses Groq quota)

Only run when you have sufficient Groq quota (expect ~120+ Groq API requests across both suites, including retries):

```bash
# Backend + Frontend must both be running
bash tests/run_tests.sh
```

---

## Frontend Type Check & Build

```bash
frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit
npm --prefix frontend run build
```

Note: `frontend/package.json` does not configure a linter (`eslint` / `biome`).

---

## Known Test Suite Warnings (Non-Blocking)

- `backend/tools.py` and `backend/main.py` emit `DeprecationWarning: datetime.datetime.utcnow() is deprecated` on Python 3.12+.
- `tests/pytest.ini` does not set `asyncio_default_fixture_loop_scope`, which prints a `PytestDeprecationWarning`.
- `tests/frontend/error.spec.ts` registers its `dialog` listener after pressing `Enter` in the XSS test (though `react-markdown` with no raw HTML already prevents script execution).
