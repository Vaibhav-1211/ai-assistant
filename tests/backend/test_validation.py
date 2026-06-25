"""
test_validation.py — Input validation tests for POST /ask.

These tests verify that the Pydantic model (AskRequest) correctly enforces:
  - min_length=1 on question (rejects empty string → 422)
  - max_length=2000 on question (rejects >2000 chars → 422)
  - Required 'question' field (missing field → 422)
  - Proper JSON body (malformed JSON → 422)

Also verifies that edge-case inputs (nonsense, unicode, XSS-like strings)
return HTTP 200 with a non-empty graceful answer rather than crashing.

Requires: backend running on http://localhost:8000.
"""


def test_empty_question_returns_422(client):
    """An empty string question ('') violates min_length=1 and is rejected with 422."""
    r = client.post("/ask", json={"question": ""})
    assert r.status_code == 422


def test_missing_question_field_returns_422(client):
    """Omitting the 'question' field entirely causes Pydantic to return 422."""
    r = client.post("/ask", json={"session_id": "some-session"})
    assert r.status_code == 422


def test_question_too_long_returns_422(client):
    """A question of 2001 characters exceeds max_length=2000 and is rejected with 422."""
    r = client.post("/ask", json={"question": "a" * 2001})
    assert r.status_code == 422


def test_question_max_length_accepted(client, unique_session):
    """A question of exactly 2000 characters (the boundary) is accepted with 200."""
    r = client.post("/ask", json={"question": "a" * 2000, "session_id": unique_session})
    assert r.status_code == 200


def test_invalid_json_returns_422(client):
    """Sending a non-JSON body with Content-Type: application/json returns 422."""
    r = client.post(
        "/ask",
        content="not json at all",
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422


def test_null_question_returns_422(client):
    """A null (None) question value is rejected with 422."""
    r = client.post("/ask", json={"question": None})
    assert r.status_code == 422


def test_numeric_question_returns_422(client):
    """A numeric value for 'question' is rejected with 422 (must be a string)."""
    r = client.post("/ask", json={"question": 12345})
    assert r.status_code == 422


def test_nonsense_question_returns_200(client, unique_session):
    """Random nonsense text still gets a 200 with a non-empty graceful answer."""
    r = client.post(
        "/ask",
        json={"question": "asdfjkl qwerty !!!! 12345", "session_id": unique_session},
    )
    assert r.status_code == 200
    assert isinstance(r.json()["answer"], str)
    assert len(r.json()["answer"]) > 0


def test_special_characters_handled(client, unique_session):
    """XSS-like special characters in the question don't crash the API."""
    r = client.post(
        "/ask",
        json={"question": "What about <script>alert(1)</script>?", "session_id": unique_session},
    )
    assert r.status_code == 200


def test_unicode_question_handled(client, unique_session):
    """Unicode characters and emoji in the question are handled without errors."""
    r = client.post(
        "/ask",
        json={"question": "Who is 🚀 the best employee? こんにちは", "session_id": unique_session},
    )
    assert r.status_code == 200


def test_whitespace_only_question_returns_422(client):
    """A question containing only whitespace characters has length > 0 but LLM handles it gracefully (or 422)."""
    # Pydantic min_length=1 passes for whitespace — the LLM should still respond gracefully
    r = client.post("/ask", json={"question": "   "})
    # Either Pydantic rejects (422) or LLM responds (200) — both are acceptable; 500 is not
    assert r.status_code in (200, 422)


def test_very_short_question_accepted(client, unique_session):
    """A single-character question satisfies min_length=1 and returns 200."""
    r = client.post("/ask", json={"question": "?", "session_id": unique_session})
    assert r.status_code == 200
