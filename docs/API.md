# API Reference

Base URL (local development): `http://localhost:8000`

Interactive OpenAPI docs are also served by FastAPI at `http://localhost:8000/docs` while the backend is running.

> **Authentication:** None. All endpoints are unauthenticated for local development.

---

## CORS Configuration

Configured in `backend/main.py`:

- Allowed origins: `http://localhost:5173`, `http://localhost:3000`, `http://127.0.0.1:5173`
- Allowed methods: `*`
- Allowed headers: `*`
- Credentials: `True`

Note that Vite's default preview server port (`http://localhost:4173`) is **not** in `allow_origins` and will be blocked by browser CORS unless added.

---

## `GET /health`

Returns service health, active session count, and the active Groq model configured via `GROQ_MODEL`. Does not call Groq.

### Response — `200 OK`

```json
{
  "status": "ok",
  "timestamp": "2026-12-26T15:00:00.123456Z",
  "active_sessions": 1,
  "model": "openai/gpt-oss-120b (Groq)"
}
```

---

## `POST /ask`

Accepts a user question and optional `session_id`, classifies intent with Groq, executes any matching mock tools sequentially, synthesizes a final Markdown answer with Groq, and persists both turns to session memory on success.

### Request Body (`AskRequest`)

| Field | Type | Required | Constraints |
|---|---|---|---|
| `question` | `string` | Yes | Stripped of leading/trailing whitespace; must be non-empty; `1` to `2000` characters |
| `session_id` | `string \| null` | No | Auto-generated UUID4 if omitted |

```json
{
  "question": "Look up Maya Rodriguez and create a high priority ticket for her team's server outage",
  "session_id": "d4e7753a-a06a-41fa-968b-fbea6eca8ade"
}
```

### Response — `200 OK` (`AskResponse`)

| Field | Type | Description |
|---|---|---|
| `answer` | `string` | Final Markdown answer from the model |
| `session_id` | `string` | Echoed or auto-generated session ID |
| `action_taken` | `string \| null` | Comma-separated tool names executed, or `null` if none |
| `action_result` | `object \| null` | Single tool output dict (when 1 tool ran), map of `{tool_name: result}` (when multiple tools ran), or `null` |
| `tokens_used` | `integer \| null` | `usage.total_tokens` from the Stage 2 Groq response |

**Single-tool example:**

```json
{
  "answer": "I looked up **Maya Rodriguez** in the Cedarline Systems directory...",
  "session_id": "6ab03471-b179-4237-906c-42a1630faac7",
  "action_taken": "get_employee_info",
  "action_result": {
    "name": "Maya Rodriguez",
    "department": "Engineering",
    "title": "Staff Software Engineer",
    "email": "maya.rodriguez@example.com",
    "manager": "Owen Brooks",
    "location": "Denver, CO",
    "hire_date": "2022-04-12",
    "team_size": 7,
    "slack_handle": "@maya.rodriguez"
  },
  "tokens_used": 637
}
```

**Multi-tool example:**

```json
{
  "answer": "I looked up Maya Rodriguez and created a high-priority ticket...",
  "session_id": "2c8b1b1e-1d0c-4a34-9f51-9a8d3c01e4a2",
  "action_taken": "get_employee_info, create_ticket",
  "action_result": {
    "get_employee_info": {
      "name": "Maya Rodriguez",
      "department": "Engineering",
      "email": "maya.rodriguez@example.com"
    },
    "create_ticket": {
      "ticket_id": "TKT-3637",
      "title": "Team server outage",
      "priority": "high",
      "department": "Engineering",
      "status": "open",
      "assigned_to": "On-Call Team",
      "sla_breach_risk": true
    }
  },
  "tokens_used": 742
}
```

### Error Responses

Internal exception strings are never returned to clients; details are logged server-side. Failed requests do not persist an orphan user message to session memory.

| Status | Cause | Example Body |
|---|---|---|
| `401` | Invalid or revoked `GROQ_API_KEY` | `{"detail": "Invalid GROQ_API_KEY. Check your backend/.env file."}` |
| `422` | Empty, whitespace-only, missing, non-string, or >2000-char `question`; malformed JSON | FastAPI/Pydantic validation error `{"detail": [...]}` |
| `429` | Groq daily request limit reached (`x-ratelimit-remaining-requests: 0`) | `{"detail": "Daily AI request limit reached. Please wait and retry later."}` |
| `429` | Groq per-minute rate limit with `retry-after` header | `{"detail": "Rate limit reached. Please retry in about 6 seconds."}` |
| `429` | Other Groq rate limit | `{"detail": "Rate limit reached. Please wait and retry."}` |
| `502` | Groq rejected request (`BadRequestError` / upstream `400`) | `{"detail": "The AI model rejected the request. Please try again."}` |
| `500` | Unexpected LLM failure | `{"detail": "An unexpected AI service error occurred. Please try again later."}` |
| `500` | Unhandled server exception (global handler) | `{"error": "Something went wrong", "detail": "An internal server error occurred."}` |

---

## `GET /session/{session_id}/history`

Returns the stored messages for `session_id` (up to 20 most recent). Reading an unknown `session_id` returns an empty list without creating a phantom session entry.

### Response — `200 OK` (`HistoryResponse`)

```json
{
  "session_id": "d4e7753a-a06a-41fa-968b-fbea6eca8ade",
  "messages": [
    {
      "role": "user",
      "content": "Who is Maya Rodriguez?"
    },
    {
      "role": "assistant",
      "content": "I looked up Maya Rodriguez in the Cedarline Systems directory..."
    }
  ],
  "message_count": 2
}
```

Unknown session response:

```json
{
  "session_id": "unknown-session-id",
  "messages": [],
  "message_count": 0
}
```

---

## `DELETE /session/{session_id}`

Deletes all messages and removes the session entry from memory. Idempotent: deleting a non-existent session still returns `200`.

### Response — `200 OK`

```json
{
  "status": "cleared",
  "session_id": "d4e7753a-a06a-41fa-968b-fbea6eca8ade"
}
```

---

## Quick `curl` Examples

```bash
# Health check
curl http://localhost:8000/health

# Ask a question
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is Maya Rodriguez?", "session_id": "demo-1"}'

# Inspect history
curl http://localhost:8000/session/demo-1/history

# Clear session
curl -X DELETE http://localhost:8000/session/demo-1
```
