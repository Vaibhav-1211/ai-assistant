"""
test_memory.py — Integration tests for conversation memory and session isolation.

Each test function creates its own fresh session via uuid.uuid4() and sends
multiple sequential messages to verify that the backend correctly persists,
retrieves, and clears conversation state.

Requires: backend running on http://localhost:8000 with a valid LLM API key.
"""

import uuid

import httpx
import pytest

BASE_URL = "http://localhost:8000"


@pytest.fixture
def client():
    """Dedicated client fixture for memory tests (mirrors conftest for clarity)."""
    with httpx.Client(base_url=BASE_URL, timeout=30.0) as c:
        yield c


def test_memory_persists_employee_context(client):
    """
    Sends 'Tell me about Noah Kim', then 'Create a ticket for his team'.
    Asserts that the second response triggers create_ticket, demonstrating
    that the LLM used the prior context (Noah's Product department) without
    the user having to repeat it.
    """
    session = str(uuid.uuid4())

    # Message 1 — employee lookup
    r1 = client.post("/ask", json={"question": "Tell me about Noah Kim", "session_id": session})
    assert r1.status_code == 200

    # Message 2 — references context from message 1
    r2 = client.post(
        "/ask",
        json={"question": "Create a ticket for his team about sprint planning issue", "session_id": session},
    )
    assert r2.status_code == 200
    data2 = r2.json()
    # Memory should have kept Noah's context; create_ticket should have fired
    assert data2.get("action_taken") is not None
    assert "create_ticket" in data2["action_taken"]


def test_memory_history_endpoint_shows_messages(client):
    """
    After sending 2 questions to a session, GET /session/{id}/history returns
    a message_count of at least 4 (2 user messages + 2 assistant replies).
    """
    session = str(uuid.uuid4())

    client.post("/ask", json={"question": "Who is Elena Novak?", "session_id": session})
    client.post("/ask", json={"question": "What department is she in?", "session_id": session})

    r = client.get(f"/session/{session}/history")
    assert r.status_code == 200
    data = r.json()
    assert data["message_count"] >= 4, (
        f"Expected >= 4 messages (2 user + 2 assistant), got {data['message_count']}"
    )


def test_memory_clears_on_delete(client):
    """
    After DELETE /session/{id}, a subsequent GET /session/{id}/history
    returns message_count == 0, confirming the session was wiped.
    """
    session = str(uuid.uuid4())

    # Seed the session with one exchange
    client.post("/ask", json={"question": "Who is Liam O'Connor?", "session_id": session})

    # Delete the session
    r_del = client.delete(f"/session/{session}")
    assert r_del.status_code == 200

    # History must be empty
    r_hist = client.get(f"/session/{session}/history")
    assert r_hist.status_code == 200
    assert r_hist.json()["message_count"] == 0


def test_different_sessions_are_isolated(client):
    """
    Session A learns about Maya Rodriguez.
    Session B — which has never mentioned Maya Rodriguez — asks 'Who did I just ask about?'
    The answer must NOT contain 'maya', proving sessions are fully isolated.
    """
    session_a = str(uuid.uuid4())
    session_b = str(uuid.uuid4())

    # Session A gains Maya Rodriguez context
    client.post("/ask", json={"question": "Tell me about Maya Rodriguez", "session_id": session_a})

    # Session B has no shared history
    r = client.post(
        "/ask",
        json={"question": "Who did I just ask about?", "session_id": session_b},
    )
    assert r.status_code == 200
    answer_lower = r.json()["answer"].lower()
    assert "maya" not in answer_lower, (
        f"Session B should not know about Maya Rodriguez, but got: {r.json()['answer']!r}"
    )
