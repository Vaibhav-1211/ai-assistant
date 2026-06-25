"""
test_health.py — Tests for the GET /health endpoint.

Covers:
  - HTTP status code
  - Response body field presence and types
  - Response time under 500 ms
"""

import time


def test_health_status_ok(client):
    """GET /health returns HTTP 200 with status field equal to 'ok'."""
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_health_has_timestamp(client):
    """Response contains a non-empty ISO-8601 timestamp string."""
    r = client.get("/health")
    ts = r.json().get("timestamp")
    assert ts is not None
    assert isinstance(ts, str)
    assert "T" in ts  # minimal ISO-8601 check


def test_health_has_model_field(client):
    """Response contains a non-empty model name string."""
    r = client.get("/health")
    model = r.json().get("model")
    assert model is not None
    assert isinstance(model, str)
    assert len(model) > 0


def test_health_has_active_sessions(client):
    """Response contains active_sessions as an integer >= 0."""
    r = client.get("/health")
    sessions = r.json().get("active_sessions")
    assert sessions is not None
    assert isinstance(sessions, int)
    assert sessions >= 0


def test_health_response_time_under_500ms(client):
    """Health endpoint responds in under 500 ms (no LLM involved)."""
    start = time.perf_counter()
    r = client.get("/health")
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert r.status_code == 200
    assert elapsed_ms < 500, f"Health check took {elapsed_ms:.1f}ms — expected < 500ms"
