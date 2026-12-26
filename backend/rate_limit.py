"""
In-memory rate limiter for POST /ask to protect Groq API quota on a public demo.

Enforces:
  - Per-visitor sliding-window limit per minute (RATE_LIMIT_PER_MINUTE, default 5)
  - Per-visitor sliding-window limit per day    (RATE_LIMIT_PER_DAY, default 30)
  - Global sliding-window cap per day           (GLOBAL_DAILY_CAP, default 100)

Client IP extraction behind a reverse proxy (e.g. Render):
  - TRUSTED_PROXY_HOPS (default 1) selects the IP appended by the trusted proxy
    counting from the RIGHT of X-Forwarded-For, so client-supplied spoofed
    leftmost entries are ignored.
  - Set TRUSTED_PROXY_HOPS=0 when running directly without a reverse proxy.
"""

import ipaddress
import os
import threading
import time
from collections import OrderedDict, deque
from typing import Optional

from fastapi import HTTPException, Request

MINUTE_SECONDS = 60
DAY_SECONDS = 86_400
MAX_TRACKED_IPS = 10_000


def _read_int_env(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    return max(value, minimum)


def _normalize_ip(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    candidate = value.strip()
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def get_client_ip(request: Request, trusted_proxy_hops: Optional[int] = None) -> str:
    """Extract the real client IP without trusting spoofed X-Forwarded-For entries."""
    hops = (
        _read_int_env("TRUSTED_PROXY_HOPS", 1, minimum=0)
        if trusted_proxy_hops is None
        else trusted_proxy_hops
    )
    direct_ip = _normalize_ip(request.client.host if request.client else None)

    if hops > 0:
        xff = request.headers.get("x-forwarded-for", "")
        parts = [p.strip() for p in xff.split(",") if p.strip()]
        if len(parts) >= hops:
            forwarded_ip = _normalize_ip(parts[-hops])
            if forwarded_ip:
                return forwarded_ip

    return direct_ip or "unknown"


class RateLimiter:
    """Sliding-window per-IP and global rate limiter with bounded IP storage."""

    def __init__(
        self,
        per_minute: int = 5,
        per_day: int = 30,
        global_per_day: int = 100,
        max_tracked_ips: int = MAX_TRACKED_IPS,
    ) -> None:
        self.per_minute = per_minute
        self.per_day = per_day
        self.global_per_day = global_per_day
        self.max_tracked_ips = max_tracked_ips
        self._lock = threading.Lock()
        self._ip_hits: OrderedDict[str, deque[float]] = OrderedDict()
        self._global_hits: deque[float] = deque()

    def _prune_deque(self, dq: deque[float], cutoff: float) -> None:
        while dq and dq[0] <= cutoff:
            dq.popleft()

    def _evict_if_needed(self, now: float) -> None:
        while len(self._ip_hits) > self.max_tracked_ips:
            self._ip_hits.popitem(last=False)

    def check_and_record(self, client_ip: str, now: Optional[float] = None) -> tuple[bool, Optional[str], Optional[int]]:
        """
        Check limits and record the hit if allowed.

        Returns:
          (allowed, error_detail, retry_after_seconds)
        """
        ts = time.monotonic() if now is None else now
        minute_cutoff = ts - MINUTE_SECONDS
        day_cutoff = ts - DAY_SECONDS

        with self._lock:
            self._prune_deque(self._global_hits, day_cutoff)
            if self.global_per_day > 0 and len(self._global_hits) >= self.global_per_day:
                retry_after = max(1, int(self._global_hits[0] + DAY_SECONDS - ts) + 1)
                return (
                    False,
                    "Daily demo limit reached across all visitors. Please try again later.",
                    retry_after,
                )

            dq = self._ip_hits.get(client_ip)
            if dq is None:
                dq = deque()
                self._ip_hits[client_ip] = dq
                self._evict_if_needed(ts)
            else:
                self._ip_hits.move_to_end(client_ip)

            self._prune_deque(dq, day_cutoff)

            # Per-day check
            if self.per_day > 0 and len(dq) >= self.per_day:
                retry_after = max(1, int(dq[0] + DAY_SECONDS - ts) + 1)
                return (
                    False,
                    f"Daily limit reached ({self.per_day} requests per day). Please try again later.",
                    retry_after,
                )

            # Per-minute check
            recent_minute = [t for t in dq if t > minute_cutoff]
            if self.per_minute > 0 and len(recent_minute) >= self.per_minute:
                retry_after = max(1, int(recent_minute[0] + MINUTE_SECONDS - ts) + 1)
                return (
                    False,
                    f"Too many requests ({self.per_minute} per minute). Please wait {retry_after} seconds.",
                    retry_after,
                )

            # Record hit only when all limits pass
            dq.append(ts)
            self._global_hits.append(ts)
            return True, None, None

    def reset(self) -> None:
        with self._lock:
            self._ip_hits.clear()
            self._global_hits.clear()


def build_default_limiter() -> RateLimiter:
    return RateLimiter(
        per_minute=_read_int_env("RATE_LIMIT_PER_MINUTE", 5, minimum=1),
        per_day=_read_int_env("RATE_LIMIT_PER_DAY", 30, minimum=1),
        global_per_day=_read_int_env("GLOBAL_DAILY_CAP", 100, minimum=1),
    )


rate_limiter = build_default_limiter()


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency helper — raises HTTP 429 when any limit is exceeded."""
    client_ip = get_client_ip(request)
    allowed, detail, retry_after = rate_limiter.check_and_record(client_ip)
    if not allowed:
        headers = {"Retry-After": str(retry_after)} if retry_after else {}
        raise HTTPException(status_code=429, detail=detail, headers=headers)
