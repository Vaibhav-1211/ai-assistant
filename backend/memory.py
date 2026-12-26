"""
In-memory conversation store.
Keyed by session_id → list of {"role": str, "content": str} dicts.
Enforces a sliding window of MAX_MESSAGES per session.
"""

from typing import Dict, List
from collections import defaultdict

_store: Dict[str, List[dict]] = defaultdict(list)

MAX_MESSAGES = 20  # sliding window per session


def get_history(session_id: str) -> List[dict]:
    """Return a copy of the conversation history without creating phantom sessions."""
    return list(_store.get(session_id, []))


def add_message(session_id: str, role: str, content: str) -> None:
    """Append a message and enforce the sliding window."""
    _store[session_id].append({"role": role, "content": content})
    if len(_store[session_id]) > MAX_MESSAGES:
        # Preserve most recent messages
        _store[session_id] = _store[session_id][-MAX_MESSAGES:]


def clear_session(session_id: str) -> None:
    """Delete all messages and remove the session entry."""
    _store.pop(session_id, None)


def session_count() -> int:
    """Return total number of active sessions (for health/debug)."""
    return len(_store)
