"""
test_rate_limit_and_cors.py — Offline tests for rate limiting, proxy IP
extraction, session cap (LRU), and CORS configuration (Groq mocked).
"""

import importlib
import os
import sys
import types
from unittest.mock import patch

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

os.environ.setdefault("GROQ_API_KEY", "test-mock-key-offline")
BACKEND_DIR = os.path.join(os.path.dirname(__file__), "../../backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import main
import memory
import rate_limit


def _fake_completion(text: str = "Hello!", tokens: int = 10):
    return types.SimpleNamespace(
        choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))],
        usage=types.SimpleNamespace(total_tokens=tokens),
    )


def _mock_request(xff: str = "", client_host: str = "198.51.100.10") -> Request:
    headers = []
    if xff:
        headers.append((b"x-forwarded-for", xff.encode("latin-1")))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/ask",
        "headers": headers,
        "client": (client_host, 12345),
    }
    return Request(scope)


# ── Proxy IP extraction (anti-spoofing) ───────────────────────────────────────

@pytest.mark.unit
def test_client_ip_ignores_spoofed_leftmost_xff():
    # Attacker sends 1.2.3.4, Render proxy appends real socket IP 203.0.113.9
    req = _mock_request(xff="1.2.3.4, 203.0.113.9", client_host="10.0.0.1")
    assert rate_limit.get_client_ip(req, trusted_proxy_hops=1) == "203.0.113.9"


@pytest.mark.unit
def test_client_ip_ignores_xff_when_zero_proxy_hops():
    req = _mock_request(xff="1.2.3.4", client_host="198.51.100.22")
    assert rate_limit.get_client_ip(req, trusted_proxy_hops=0) == "198.51.100.22"


@pytest.mark.unit
def test_client_ip_falls_back_on_invalid_xff():
    req = _mock_request(xff="not-an-ip", client_host="198.51.100.33")
    assert rate_limit.get_client_ip(req, trusted_proxy_hops=1) == "198.51.100.33"


@pytest.mark.unit
def test_client_ip_falls_back_when_fewer_hops_than_expected():
    req = _mock_request(xff="1.2.3.4", client_host="198.51.100.44")
    assert rate_limit.get_client_ip(req, trusted_proxy_hops=2) == "198.51.100.44"


# ── RateLimiter logic ─────────────────────────────────────────────────────────

@pytest.mark.unit
def test_rate_limiter_per_minute_blocks_sixth_request():
    limiter = rate_limit.RateLimiter(per_minute=5, per_day=30, global_per_day=100)
    t = 1000.0
    for i in range(5):
        allowed, _, _ = limiter.check_and_record("203.0.113.1", now=t + i)
        assert allowed is True
    allowed, detail, retry_after = limiter.check_and_record("203.0.113.1", now=t + 10)
    assert allowed is False
    assert "5 per minute" in detail
    assert retry_after is not None and retry_after >= 1
    # Allowed again after 60s window expires
    allowed, _, _ = limiter.check_and_record("203.0.113.1", now=t + 61)
    assert allowed is True


@pytest.mark.unit
def test_rate_limiter_per_day_blocks_after_daily_limit():
    limiter = rate_limit.RateLimiter(per_minute=100, per_day=3, global_per_day=100)
    t = 2000.0
    for i in range(3):
        assert limiter.check_and_record("203.0.113.2", now=t + i * 120)[0] is True
    allowed, detail, retry_after = limiter.check_and_record("203.0.113.2", now=t + 500)
    assert allowed is False
    assert "3 requests per day" in detail
    assert retry_after is not None and retry_after >= 1


@pytest.mark.unit
def test_rate_limiter_global_daily_cap_blocks_new_visitors():
    limiter = rate_limit.RateLimiter(per_minute=100, per_day=100, global_per_day=2)
    t = 3000.0
    assert limiter.check_and_record("203.0.113.10", now=t)[0] is True
    assert limiter.check_and_record("203.0.113.11", now=t + 1)[0] is True
    allowed, detail, retry_after = limiter.check_and_record("203.0.113.12", now=t + 2)
    assert allowed is False
    assert "Daily demo limit" in detail
    assert retry_after is not None and retry_after >= 1


@pytest.mark.unit
def test_rate_limiter_bounds_tracked_ips():
    limiter = rate_limit.RateLimiter(per_minute=5, per_day=30, global_per_day=100, max_tracked_ips=3)
    for i in range(10):
        limiter.check_and_record(f"203.0.113.{i}", now=1000.0 + i)
    assert len(limiter._ip_hits) <= 3


# ── HTTP integration for /ask rate limiting (Groq mocked) ────────────────────

def test_ask_endpoint_enforces_rate_limit_and_spoofed_xff_header(monkeypatch):
    test_limiter = rate_limit.RateLimiter(per_minute=5, per_day=30, global_per_day=100)
    monkeypatch.setattr(rate_limit, "rate_limiter", test_limiter)
    with patch.object(main.client.chat.completions, "create") as mock_create:
        mock_create.side_effect = lambda **kw: _fake_completion(
            '{"tools": []}' if "intent" in kw["messages"][0]["content"].lower() else "Hi"
        )
        tc = TestClient(main.app)
        for i in range(5):
            # Attacker rotates spoofed leftmost IP, proxy appends constant 203.0.113.77
            r = tc.post(
                "/ask",
                json={"question": f"Hello {i}"},
                headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.77"},
            )
            assert r.status_code == 200, r.text

        blocked = tc.post(
            "/ask",
            json={"question": "One too many"},
            headers={"X-Forwarded-For": "10.0.0.99, 203.0.113.77"},
        )
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
        # 5 allowed requests × 2 stages = 10 Groq calls; 6th burned 0 calls
        assert mock_create.call_count == 10


# ── Memory session cap (LRU) ─────────────────────────────────────────────────

@pytest.mark.unit
def test_memory_caps_sessions_with_lru_eviction(monkeypatch):
    memory._store.clear()
    monkeypatch.setattr(memory, "MAX_SESSIONS", 3)
    memory.add_message("s1", "user", "one")
    memory.add_message("s2", "user", "two")
    memory.add_message("s3", "user", "three")
    # Touch s1 so s2 becomes least recently used
    assert memory.get_history("s1")[0]["content"] == "one"
    memory.add_message("s4", "user", "four")
    assert memory.session_count() == 3
    assert memory.get_history("s2") == []
    assert memory.get_history("s1")[0]["content"] == "one"
    assert memory.get_history("s4")[0]["content"] == "four"
    memory._store.clear()


# ── CORS parsing & middleware ────────────────────────────────────────────────

@pytest.mark.unit
def test_parse_allowed_origins_defaults_include_preview_4173(monkeypatch):
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    origins = main._parse_allowed_origins()
    assert "http://localhost:5173" in origins
    assert "http://localhost:4173" in origins
    assert "*" not in origins


@pytest.mark.unit
def test_parse_allowed_origins_strips_wildcard_and_trailing_slash(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", " https://demo.example.com/ , * , https://app.example.com ")
    origins = main._parse_allowed_origins()
    assert origins == ["https://demo.example.com", "https://app.example.com"]
    assert "*" not in origins


def test_cors_allows_default_and_preview_blocks_unlisted():
    tc = TestClient(main.app)

    r_dev = tc.get("/health", headers={"Origin": "http://localhost:5173"})
    assert r_dev.headers.get("access-control-allow-origin") == "http://localhost:5173"

    r_preview = tc.get("/health", headers={"Origin": "http://localhost:4173"})
    assert r_preview.headers.get("access-control-allow-origin") == "http://localhost:4173"

    r_blocked = tc.get("/health", headers={"Origin": "https://evil.example.com"})
    assert r_blocked.headers.get("access-control-allow-origin") is None

    r_preflight = tc.options(
        "/ask",
        headers={
            "Origin": "http://localhost:4173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert r_preflight.status_code == 200
    assert r_preflight.headers.get("access-control-allow-origin") == "http://localhost:4173"
