"""
FastAPI Enterprise AI Assistant — main application.

Flow for POST /ask:
  1. Validate request via Pydantic
  2. Load session conversation history
  3. Add user message to history
  4. Call Groq (lightweight) to classify intent → list of tools + params
  5. Execute detected tools in sequence, collecting results
  6. Call Groq (full) with history + all tool results → final answer
  7. Persist assistant response to history
  8. Return AskResponse
"""

import json
import logging
import os
import time
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from groq import AuthenticationError, BadRequestError, Groq, RateLimitError

from memory import add_message, clear_session, get_history, session_count
from models import AskRequest, AskResponse, HistoryMessage, HistoryResponse
from rate_limit import enforce_rate_limit
from tools import (
    create_ticket,
    generate_report,
    get_employee_info,
    query_knowledge_base,
)

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# FastAPI app
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Enterprise AI Assistant API",
    description="FastAPI backend powered by Groq",
    version="1.0.0",
)

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
]


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "")
    if not raw.strip():
        return list(DEFAULT_ALLOWED_ORIGINS)
    origins = []
    for item in raw.split(","):
        origin = item.strip().rstrip("/")
        # Explicitly reject wildcard origins
        if origin and origin != "*":
            origins.append(origin)
    return origins or list(DEFAULT_ALLOWED_ORIGINS)


ALLOWED_ORIGINS = _parse_allowed_origins()

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

# ─────────────────────────────────────────────────────────────────────────────
# Groq client
# ─────────────────────────────────────────────────────────────────────────────

_api_key = os.getenv("GROQ_API_KEY")
if not _api_key:
    raise RuntimeError("GROQ_API_KEY not set. Copy .env.example → .env and fill it in.")

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_INTENT_MODEL = os.getenv("GROQ_INTENT_MODEL", GROQ_MODEL)

client = Groq(api_key=_api_key)

# ─────────────────────────────────────────────────────────────────────────────
# Prompts
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an enterprise AI assistant for Cedarline Systems, a mid-size technology company. You are helpful, professional, and concise. You have access to these business tools:

1. create_ticket - Create support/IT/HR tickets
2. get_employee_info - Look up employee directory
3. generate_report - Generate business reports (sales, support, hr, engineering)
4. query_knowledge_base - Search company policies and documentation

When a user's question requires a business action, decide which tool to call, extract the required parameters from the user's message, call the appropriate tool function, and incorporate the result into your response. Always explain what action you took and show the result clearly.

If a question is ambiguous, make a reasonable assumption and state it. If a question is invalid or outside your scope, explain what you CAN help with.

Never make up employee names or company data beyond what the tools return.
"""

INTENT_SYSTEM = """\
You are a strict JSON intent classifier. Analyze the conversation and respond ONLY with \
a valid JSON object — no markdown fences, no explanation, nothing else.

Schema:
{"tools": [{"tool": "<name>", "params": {<key_value_pairs>}}]}

Available tools and their required params:
- create_ticket:        {title: str, priority: str [low|medium|high|critical], department: str}
- get_employee_info:    {name: str}
- generate_report:      {report_type: str [sales|support|hr|engineering], date_range: str}
- query_knowledge_base: {topic: str [leave policy|expense policy|remote work|onboarding|performance review]}

Rules:
- Return an EMPTY list if no tool is needed (general conversation, greetings, etc.)
- If multiple tools are needed (e.g. lookup employee AND create ticket), list them IN ORDER.
- For generate_report, if type is unclear, default to "sales" and note the assumption.
- For create_ticket, infer department from context (e.g. employee's department).
- Extract parameters verbatim from the user's message where possible.

Examples:
User: "Who is Amina Diallo?"
→ {"tools": [{"tool": "get_employee_info", "params": {"name": "Amina Diallo"}}]}

User: "Create a high priority ticket for SSO login issue"
→ {"tools": [{"tool": "create_ticket", "params": {"title": "SSO login issue", "priority": "high", "department": "IT"}}]}

User: "Look up Maya Rodriguez and open a critical ticket for her team's outage"
→ {"tools": [{"tool": "get_employee_info", "params": {"name": "Maya Rodriguez"}}, {"tool": "create_ticket", "params": {"title": "Team server outage", "priority": "critical", "department": "Engineering"}}]}

User: "I need a report"
→ {"tools": [{"tool": "generate_report", "params": {"report_type": "sales", "date_range": "last 30 days"}}]}

User: "What is the leave policy?"
→ {"tools": [{"tool": "query_knowledge_base", "params": {"topic": "leave policy"}}]}

User: "Hello, how are you?"
→ {"tools": []}
"""

# ─────────────────────────────────────────────────────────────────────────────
# Middleware — request/response logging
# ─────────────────────────────────────────────────────────────────────────────

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        f"{request.method} {request.url.path} → {response.status_code} ({duration_ms:.1f}ms)"
    )
    return response


# ─────────────────────────────────────────────────────────────────────────────
# Global exception handler
# ─────────────────────────────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Something went wrong", "detail": "An internal server error occurred."},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Helper — tool dispatcher
# ─────────────────────────────────────────────────────────────────────────────

def _dispatch_tool(tool_name: str, params: dict) -> dict | str:
    """Execute a named tool with the given params. Returns tool output."""
    if tool_name == "create_ticket":
        return create_ticket(
            title=params.get("title", "Untitled Issue"),
            priority=params.get("priority", "medium"),
            department=params.get("department", "General IT"),
        )
    elif tool_name == "get_employee_info":
        return get_employee_info(name=params.get("name", ""))
    elif tool_name == "generate_report":
        return generate_report(
            report_type=params.get("report_type", "sales"),
            date_range=params.get("date_range", "last 30 days"),
        )
    elif tool_name == "query_knowledge_base":
        content = query_knowledge_base(topic=params.get("topic", ""))
        return {"topic": params.get("topic", ""), "content": content}
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "active_sessions": session_count(),
        "model": f"{GROQ_MODEL} (Groq)",
    }


@app.delete("/session/{session_id}")
def delete_session(session_id: str):
    clear_session(session_id)
    logger.info(f"Session cleared: {session_id[:8]}…")
    return {"status": "cleared", "session_id": session_id}


@app.get("/session/{session_id}/history", response_model=HistoryResponse)
def get_session_history(session_id: str):
    messages = get_history(session_id)
    return HistoryResponse(
        session_id=session_id,
        messages=[HistoryMessage(**m) for m in messages],
        message_count=len(messages),
    )


@app.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest, http_request: Request):
    # Enforce per-visitor and global quota limits BEFORE calling Groq
    enforce_rate_limit(http_request)

    session_id = request.session_id
    question = request.question

    logger.info(
        f"[ASK] session={session_id[:8]}… | chars={len(question)} | "
        f"preview={question[:60]!r}"
    )

    # 1. Read prior history (persist user + assistant only after completion succeeds)
    prior_history = get_history(session_id)
    history = prior_history + [{"role": "user", "content": question}]

    # ── 2. Intent classification (lightweight Groq call) ────────────────────
    tools_to_run: list[dict] = []
    try:
        history_text = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in history
        )

        intent_completion = client.chat.completions.create(
            model=GROQ_INTENT_MODEL,
            messages=[
                {"role": "system", "content": INTENT_SYSTEM},
                {"role": "user", "content": f"Conversation:\n{history_text}\n\nReturn JSON now:"}
            ],
            temperature=0,
            max_tokens=1024,
        )
        raw = (intent_completion.choices[0].message.content or "").strip()

        # Strip any accidental markdown backticks the model might add
        raw = raw.replace("```json", "").replace("```", "").strip()

        intent_data = json.loads(raw)
        tools_to_run = intent_data.get("tools", [])
        logger.info(f"Intent detected: {[t['tool'] for t in tools_to_run]}")
    except (json.JSONDecodeError, KeyError, Exception) as e:
        logger.warning(f"Intent classification failed ({type(e).__name__}); proceeding without tools")

    # ── 3. Execute tools ─────────────────────────────────────────────────────
    tool_results: list[dict] = []
    actions_taken: list[str] = []

    for tool_call in tools_to_run:
        tool_name = tool_call.get("tool", "")
        params = tool_call.get("params", {})
        try:
            result = _dispatch_tool(tool_name, params)
            tool_results.append({"tool": tool_name, "params": params, "result": result})
            actions_taken.append(tool_name)
            logger.info(f"Tool '{tool_name}' executed successfully")
        except Exception as e:
            logger.error(f"Tool '{tool_name}' failed: {e}")
            tool_results.append({"tool": tool_name, "error": str(e)})

    # ── 4. Build enriched message for the final Groq call ───────────────────
    user_message_to_send = question
    if tool_results:
        # Append tool context directly into the user turn we're about to send
        tool_context_block = (
            "\n\n---\n[TOOL EXECUTION RESULTS]\n"
            + json.dumps(tool_results, indent=2)
            + "\n---\n\n"
            "Use the tool results above to formulate your response. "
            "Be specific about what was found/created."
        )
        user_message_to_send = question + tool_context_block

    # ── 5. Final answer from Groq ────────────────────────────────────────────
    try:
        # Build OpenAI-compatible messages array (system + history + user)
        messages_for_groq = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in prior_history:
            role = "assistant" if msg["role"] == "assistant" else "user"
            messages_for_groq.append({"role": role, "content": msg["content"]})
        messages_for_groq.append({"role": "user", "content": user_message_to_send})

        final_completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages_for_groq,
            temperature=0.7,
            max_tokens=2048,
        )
        answer = final_completion.choices[0].message.content or ""
        tokens_used = final_completion.usage.total_tokens if final_completion.usage else None
    except RateLimitError as e:
        resp = getattr(e, "response", None)
        headers = getattr(resp, "headers", {}) or {}
        retry_after = headers.get("retry-after")
        remaining_req = headers.get("x-ratelimit-remaining-requests")
        logger.warning(
            f"Groq rate limit hit: remaining_requests={remaining_req}, retry_after={retry_after}"
        )
        if remaining_req == "0":
            detail = "Daily AI request limit reached. Please wait and retry later."
        elif retry_after:
            detail = f"Rate limit reached. Please retry in about {retry_after} seconds."
        else:
            detail = "Rate limit reached. Please wait and retry."
        raise HTTPException(status_code=429, detail=detail)
    except AuthenticationError:
        logger.error("Groq authentication failed — check GROQ_API_KEY")
        raise HTTPException(status_code=401, detail="Invalid GROQ_API_KEY. Check your backend/.env file.")
    except BadRequestError as e:
        logger.warning(f"Groq rejected request (400): {e}")
        raise HTTPException(status_code=502, detail="The AI model rejected the request. Please try again.")
    except Exception as e:
        logger.error(f"Unexpected LLM error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected AI service error occurred. Please try again later.")

    # ── 6. Persist user + assistant turn atomically on success ───────────────
    add_message(session_id, "user", question)
    add_message(session_id, "assistant", answer)
    logger.info(
        f"[DONE] session={session_id[:8]}… | tokens={tokens_used} | "
        f"tools={actions_taken}"
    )

    # ── 7. Build response ────────────────────────────────────────────────────
    combined_result = None
    if tool_results:
        if len(tool_results) == 1:
            combined_result = tool_results[0].get("result")
        else:
            combined_result = {r["tool"]: r.get("result") for r in tool_results}

    return AskResponse(
        answer=answer,
        session_id=session_id,
        action_taken=", ".join(actions_taken) if actions_taken else None,
        action_result=combined_result,
        tokens_used=tokens_used,
    )
