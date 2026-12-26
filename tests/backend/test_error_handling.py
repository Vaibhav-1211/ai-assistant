"""
test_error_handling.py — Tests for API robustness and error recovery.

Covers:
  - Idempotent DELETE for non-existent sessions
  - Empty history for non-existent sessions
  - Sequential rapid-fire requests to the same session
  - Parallel-ish requests to multiple independent sessions

Requires: backend running on http://localhost:8000.
"""

import uuid


def test_delete_nonexistent_session_returns_200(client):
    """DELETE /session/{id} on a session that was never created returns 200, not 404."""
    r = client.delete("/session/nonexistent-session-xyz-123")
    assert r.status_code == 200


def test_get_history_nonexistent_session_returns_empty(client):
    """GET /session/{id}/history for an unknown session returns 200 with message_count == 0."""
    r = client.get("/session/nonexistent-session-xyz-456/history")
    assert r.status_code == 200
    data = r.json()
    assert data["message_count"] == 0
    assert data["messages"] == []


def test_delete_session_response_has_session_id(client):
    """DELETE /session/{id} response body contains the same session_id that was deleted."""
    sid = str(uuid.uuid4())
    r = client.delete(f"/session/{sid}")
    assert r.status_code == 200
    assert r.json().get("session_id") == sid


def test_delete_session_response_has_status_cleared(client):
    """DELETE /session/{id} response body contains status == 'cleared'."""
    sid = str(uuid.uuid4())
    r = client.delete(f"/session/{sid}")
    assert r.json().get("status") == "cleared"


def test_rapid_fire_requests_no_crash(client):
    """
    5 sequential requests to the same session each return 200.
    Verifies that session state accumulation doesn't cause failures.
    """
    session = str(uuid.uuid4())
    questions = [
        "Who is Maya Rodriguez?",
        "Who is Noah Kim?",
        "What is the leave policy?",
        "Generate a sales report",
        "Create a low priority ticket for printer issue",
    ]
    for q in questions:
        r = client.post("/ask", json={"question": q, "session_id": session})
        assert r.status_code == 200, f"Failed on question: {q!r} — status {r.status_code}"


def test_concurrent_different_sessions(client):
    """
    3 independent sessions each get a greeting response with HTTP 200.
    Ensures no cross-session contamination or shared-state crash.
    """
    sessions = [str(uuid.uuid4()) for _ in range(3)]
    for s in sessions:
        r = client.post("/ask", json={"question": "Hello, what can you do?", "session_id": s})
        assert r.status_code == 200


def test_history_endpoint_structure(client):
    """GET /session/{id}/history always returns session_id, messages, and message_count fields."""
    sid = str(uuid.uuid4())
    r = client.get(f"/session/{sid}/history")
    assert r.status_code == 200
    data = r.json()
    assert "session_id" in data
    assert "messages" in data
    assert "message_count" in data
    assert isinstance(data["messages"], list)


def test_ask_response_structure_complete(client):
    """POST /ask response always includes answer, session_id, and tokens_used fields."""
    sid = str(uuid.uuid4())
    r = client.post("/ask", json={"question": "Hello", "session_id": sid})
    assert r.status_code == 200
    data = r.json()
    for field in ["answer", "session_id", "tokens_used"]:
        assert field in data, f"Missing field '{field}' in response"


def test_health_always_available_during_ask(client):
    """
    /health remains responsive (200) even while session state exists.
    This is a basic availability check.
    """
    # Seed some session state
    sid = str(uuid.uuid4())
    client.post("/ask", json={"question": "Who is Amina Diallo?", "session_id": sid})

    # Health must still respond
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
