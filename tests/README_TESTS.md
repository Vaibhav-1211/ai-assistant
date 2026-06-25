# 🧪 Enterprise Assistant — Test Suite

Automated end-to-end test suite covering the FastAPI backend and React TypeScript frontend.

---

## Structure

```
tests/
├── backend/
│   ├── conftest.py          # Shared pytest fixtures (client, unique_session)
│   ├── test_health.py       # GET /health — status, fields, response time
│   ├── test_ask_endpoint.py # POST /ask — structure, tool calling (all 4 tools)
│   ├── test_memory.py       # Conversation memory, history endpoint, session isolation
│   ├── test_tools.py        # ⚡ Pure unit tests — no server needed
│   ├── test_validation.py   # Pydantic model constraints (empty, too long, bad JSON)
│   └── test_error_handling.py # Edge cases, rapid-fire requests, error recovery
├── frontend/
│   ├── chat.spec.ts         # Basic UI — load, input, chips, send, AI response
│   ├── memory.spec.ts       # Multi-turn memory, session reset (New Conversation)
│   ├── actions.spec.ts      # Action cards, tool badges, sidebar quick actions
│   ├── error.spec.ts        # Error recovery, Shift+Enter, disabled state, XSS guard
│   └── playwright.config.ts # Playwright configuration
├── requirements-test.txt    # Python test dependencies
├── pytest.ini               # pytest configuration
├── run_tests.sh             # One command to run everything
└── README_TESTS.md          # This file
```

---

## Installation

### Python (backend tests)

```bash
pip install -r tests/requirements-test.txt
```

### Playwright (frontend tests)

```bash
cd tests/frontend
npm install -D @playwright/test    # if not already in frontend/package.json
npx playwright install chromium
```

---

## Running Tests

### Step 1 — Unit tests only (no servers or API key needed)

These test the four tool functions directly by importing `backend/tools.py`:

```bash
cd tests
pytest backend/test_tools.py -v
```

**Expected: ~30 tests, all pass offline in < 1 second.**

---

### Step 2 — Backend integration tests (backend must be running)

Start the backend first:

```bash
cd backend
uvicorn main:app --reload
```

Then run all backend tests:

```bash
cd tests
pytest backend/ -v
```

Or run individual test files:

```bash
pytest backend/test_health.py -v          # 5 tests  — no LLM
pytest backend/test_validation.py -v      # 12 tests — no LLM for 422s, LLM for 200s
pytest backend/test_ask_endpoint.py -v    # 18 tests — LLM required
pytest backend/test_memory.py -v          # 4 tests  — LLM required
pytest backend/test_error_handling.py -v  # 8 tests  — mostly no LLM
```

---

### Step 3 — Frontend Playwright tests (both servers must be running)

Start both servers:

```bash
# Terminal 1
cd backend && uvicorn main:app --reload

# Terminal 2
cd frontend && npm run dev
```

Then run Playwright:

```bash
cd tests/frontend
npx playwright test --config=playwright.config.ts
```

Run a single spec file:

```bash
npx playwright test chat.spec.ts --config=playwright.config.ts
npx playwright test memory.spec.ts --config=playwright.config.ts
npx playwright test actions.spec.ts --config=playwright.config.ts
npx playwright test error.spec.ts --config=playwright.config.ts
```

View the HTML report after a run:

```bash
npx playwright show-report playwright-report
```

---

### Step 4 — Everything at once

```bash
bash tests/run_tests.sh
```

This script:
1. Checks the backend is up on port 8000
2. Checks the frontend is up on port 5173
3. Runs all backend test files in order (unit → fast → integration → memory → error)
4. Runs all Playwright frontend tests
5. Prints a colour-coded summary

---

## Test File Coverage

| File | Type | Requires LLM | Count | What it tests |
|---|---|---|---|---|
| `test_tools.py` | Unit | ❌ No | ~30 | All 4 tool functions directly |
| `test_health.py` | Integration | ❌ No | 5 | `/health` fields and response time |
| `test_validation.py` | Integration | Partial | 12 | Pydantic input constraints |
| `test_ask_endpoint.py` | Integration | ✅ Yes | 18 | POST /ask + tool calling |
| `test_memory.py` | Integration | ✅ Yes | 4 | Session memory + isolation |
| `test_error_handling.py` | Integration | Partial | 8 | Robustness + rapid requests |
| `chat.spec.ts` | E2E | ✅ Yes | 13 | UI load, input, send, AI response |
| `memory.spec.ts` | E2E | ✅ Yes | 4 | Multi-turn memory, session reset |
| `actions.spec.ts` | E2E | ✅ Yes | 12 | Action cards, badges, quick actions |
| `error.spec.ts` | E2E | ✅ Yes | 8 | Error recovery, edge cases |

**Total: ~114 test cases**

---

## Expected Pass/Fail Counts

### Offline (no backend)

```
pytest backend/test_tools.py -v
→ 30 passed, 0 failed
```

### With backend + valid GROQ_API_KEY

```
pytest backend/ -v
→ ~77 passed, 0 failed (a few validation tests allow 200 OR 422)
```

### Frontend E2E (both servers + API key)

```
npx playwright test
→ ~37 passed, 0 failed
```

> **Note:** Memory tests (`test_memory_persists_employee_context`, `memory.spec.ts`) can occasionally
> fail if the LLM does not infer the department from context. This is a non-deterministic LLM
> behaviour, not a bug. Re-run with `--retries 2` to confirm stability.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ConnectionRefusedError` | Backend is not running — `uvicorn main:app --reload` |
| `TimeoutError` in Playwright | LLM response was slow — increase `waitForTimeout` or set `retries: 2` |
| `422` on valid questions | Check your `.env` has `GROQ_API_KEY` set correctly |
| `500` from backend | Check `uvicorn` terminal for Python tracebacks |
| Playwright can't find element | The selector changed — check `MessageBubble.tsx` class names |
| Screenshots saved | Check `tests/frontend/playwright-report/` folder |

---

## Markers (pytest)

Run only a subset using `-m`:

```bash
pytest backend/ -m unit          # tools.py only (no server)
pytest backend/ -m integration   # all tests requiring backend
pytest backend/ -m memory        # session memory tests only
pytest backend/ -m validation    # input validation tests only
```
