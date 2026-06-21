"""Shared data structures for the agent system."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Context:
    """Everything an agent needs to act on one user turn."""
    user: dict[str, Any]                 # row from users table
    usage: dict[str, dict]               # service -> {usage_count, last_used}
    message: str = ""                    # current user message (English)
    language: str = "en"                 # user's chosen language code
    session: dict[str, Any] = field(default_factory=dict)  # mutable flow state
    history: list[dict] = field(default_factory=list)


@dataclass
class Reply:
    """What an agent returns for one turn."""
    text: str
    agent: str
    suggestions: list[str] = field(default_factory=list)   # quick-reply chips
    events: list[tuple] = field(default_factory=list)       # (event_type, service, detail)
    flow: dict | None = None             # active guided-flow state (or None to clear)
    done_flow: bool = False              # set True when a guided flow just finished
