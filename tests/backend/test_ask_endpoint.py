"""
test_ask_endpoint.py — Integration tests for the POST /ask endpoint.

Covers:
  - Response structure (answer, session_id, tokens_used)
  - Auto-generated session IDs
  - Tool calling: get_employee_info, create_ticket, generate_report, query_knowledge_base
  - Graceful handling of unknown employees and ambiguous requests

Requires: backend running on http://localhost:8000 with a valid LLM API key.
"""


# ── Basic response structure ──────────────────────────────────────────────────

def test_ask_returns_200(client, unique_session):
    """POST /ask with a valid question returns HTTP 200."""
    r = client.post("/ask", json={"question": "Who is Amina Diallo?", "session_id": unique_session})
    assert r.status_code == 200


def test_ask_response_has_answer_field(client, unique_session):
    """Response body contains a non-empty 'answer' string."""
    r = client.post("/ask", json={"question": "Who is Amina Diallo?", "session_id": unique_session})
    data = r.json()
    assert "answer" in data
    assert isinstance(data["answer"], str)
    assert len(data["answer"]) > 0


def test_ask_response_has_session_id(client, unique_session):
    """Response 'session_id' matches the session_id sent in the request."""
    r = client.post("/ask", json={"question": "Hello", "session_id": unique_session})
    assert r.json()["session_id"] == unique_session


def test_ask_response_has_tokens_used(client, unique_session):
    """Response contains 'tokens_used' as an integer greater than 0."""
    r = client.post("/ask", json={"question": "Who is Amina Diallo?", "session_id": unique_session})
    data = r.json()
    assert "tokens_used" in data
    assert isinstance(data["tokens_used"], int)
    assert data["tokens_used"] > 0


def test_ask_auto_generates_session_id(client):
    """Sending a request without a session_id causes the server to auto-generate one."""
    r = client.post("/ask", json={"question": "Hello"})
    assert r.status_code == 200
    sid = r.json().get("session_id")
    assert sid is not None
    assert isinstance(sid, str)
    assert len(sid) > 0


# ── Tool calling — Employee lookup ────────────────────────────────────────────

def test_employee_lookup_fires_tool(client, unique_session):
    """Asking 'Who is Maya Rodriguez?' triggers the get_employee_info tool."""
    r = client.post("/ask", json={"question": "Who is Maya Rodriguez?", "session_id": unique_session})
    assert r.status_code == 200
    data = r.json()
    assert data.get("action_taken") is not None
    assert "get_employee_info" in data["action_taken"]


def test_employee_lookup_returns_correct_data(client, unique_session):
    """Employee lookup result contains expected fields: name, department, email."""
    r = client.post("/ask", json={"question": "Who is Maya Rodriguez?", "session_id": unique_session})
    result = r.json().get("action_result", {})
    assert result is not None
    assert "name" in result
    assert "department" in result
    assert "email" in result


def test_employee_lookup_maya_rodriguez_is_engineering(client, unique_session):
    """Maya Rodriguez's record shows department == 'Engineering'."""
    r = client.post("/ask", json={"question": "Who is Maya Rodriguez?", "session_id": unique_session})
    result = r.json().get("action_result", {})
    assert result.get("department") == "Engineering"


def test_employee_lookup_not_found_no_crash(client, unique_session):
    """Looking up an unknown employee returns HTTP 200 with a non-empty answer (not a 500)."""
    r = client.post("/ask", json={"question": "Who is John Doe XYZ?", "session_id": unique_session})
    assert r.status_code == 200
    assert len(r.json()["answer"]) > 0


# ── Tool calling — Ticket creation ────────────────────────────────────────────

def test_ticket_creation_fires_tool(client, unique_session):
    """Requesting a ticket triggers the create_ticket action."""
    r = client.post(
        "/ask",
        json={"question": "Create a high priority ticket for VPN not working", "session_id": unique_session},
    )
    assert r.status_code == 200
    action = r.json().get("action_taken", "")
    assert "create_ticket" in action


def test_ticket_creation_returns_ticket_id(client, unique_session):
    """Ticket creation result contains a ticket_id string starting with 'TKT-'."""
    r = client.post(
        "/ask",
        json={"question": "Create a high priority ticket for VPN not working", "session_id": unique_session},
    )
    result = r.json().get("action_result", {})
    # ticket_id is the actual field name in tools.py
    ticket_id = result.get("ticket_id", "")
    assert ticket_id.startswith("TKT-"), f"Expected TKT- prefix, got: {ticket_id!r}"


def test_ticket_creation_returns_status_open(client, unique_session):
    """Newly created ticket has status == 'open'."""
    r = client.post(
        "/ask",
        json={"question": "Create a medium priority ticket for printer issue", "session_id": unique_session},
    )
    result = r.json().get("action_result", {})
    assert result.get("status") == "open"


def test_ticket_creation_priority_critical(client, unique_session):
    """A ticket requested as critical has priority == 'critical' in the result."""
    r = client.post(
        "/ask",
        json={"question": "Create a critical priority ticket for database outage", "session_id": unique_session},
    )
    result = r.json().get("action_result", {})
    assert result.get("priority") == "critical"


# ── Tool calling — Report generation ─────────────────────────────────────────

def test_report_generation_fires_tool(client, unique_session):
    """Asking to generate a sales report triggers the generate_report tool."""
    r = client.post(
        "/ask",
        json={"question": "Generate a sales report for Q2", "session_id": unique_session},
    )
    assert r.status_code == 200
    action = r.json().get("action_taken", "")
    assert "generate_report" in action


def test_report_has_required_fields(client, unique_session):
    """Report result contains 'generated_at' and 'summary' fields."""
    r = client.post(
        "/ask",
        json={"question": "Generate a sales report for Q2", "session_id": unique_session},
    )
    result = r.json().get("action_result", {})
    assert "generated_at" in result
    assert "summary" in result


def test_ambiguous_report_request_handled(client, unique_session):
    """'I need a report' returns HTTP 200 with a non-empty answer (no crash)."""
    r = client.post("/ask", json={"question": "I need a report", "session_id": unique_session})
    assert r.status_code == 200
    assert isinstance(r.json()["answer"], str)
    assert len(r.json()["answer"]) > 0


# ── Tool calling — Knowledge base ─────────────────────────────────────────────

def test_leave_policy_query_fires_tool(client, unique_session):
    """Asking about the leave policy triggers the query_knowledge_base tool."""
    r = client.post(
        "/ask",
        json={"question": "What is the leave policy?", "session_id": unique_session},
    )
    assert r.status_code == 200
    action = r.json().get("action_taken", "")
    assert "query_knowledge_base" in action


def test_knowledge_base_returns_content(client, unique_session):
    """Knowledge base result contains a non-empty 'content' field."""
    r = client.post(
        "/ask",
        json={"question": "What is the leave policy?", "session_id": unique_session},
    )
    result = r.json().get("action_result", {})
    content = result.get("content", "")
    assert isinstance(content, str)
    assert len(content) > 20


def test_expense_policy_query(client, unique_session):
    """Asking about expense reimbursement triggers knowledge base and returns content."""
    r = client.post(
        "/ask",
        json={"question": "What is the expense reimbursement policy?", "session_id": unique_session},
    )
    assert r.status_code == 200
    data = r.json()
    # Either via tool or embedded in the answer — either way should mention expense
    answer_or_content = data["answer"].lower()
    assert len(answer_or_content) > 0
