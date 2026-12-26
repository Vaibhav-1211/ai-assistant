"""
In-memory conversation store.
Keyed by session_id → list of {"role": str, "content": str} dicts.
Enforces:
  - Sliding window of MAX_MESSAGES per session
  - Bounded total sessions (MAX_SESSIONS, LRU eviction) so memory cannot grow unbounded
"""

import os
from collections import OrderedDict
from typing import List

_store: "OrderedDict[str, List[dict]]" = OrderedDict()

MAX_MESSAGES = 20  # sliding window per session


def _read_max_sessions() -> int:
    raw = os.getenv("MAX_SESSIONS", "200").strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return 200


MAX_SESSIONS = _read_max_sessions()


def get_history(session_id: str) -> List[dict]:
    """Return a copy of the conversation history without creating phantom sessions."""
    messages = _store.get(session_id)
    if messages is None:
        return []
    _store.move_to_end(session_id)
    return list(messages)


def add_message(session_id: str, role: str, content: str) -> None:
    """Append a message, enforce the sliding window, and cap total stored sessions."""
    messages = _store.get(session_id)
    if messages is None:
        messages = []
        _store[session_id] = messages
    else:
        _store.move_to_end(session_id)

    messages.append({"role": role, "content": content})
    if len(messages) > MAX_MESSAGES:
        _store[session_id] = messages[-MAX_MESSAGES:]

    while len(_store) > MAX_SESSIONS:
        _store.popitem(last=False)


def clear_session(session_id: str) -> None:
    """Delete all messages and remove the session entry."""
    _store.pop(session_id, None)


def session_count() -> int:
    """Return total number of active sessions (for health/debug)."""
    return len(_store)
