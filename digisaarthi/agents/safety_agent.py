"""Trust & Safety Agent.

Two jobs:
1. Detect risky / fraud-related messages and respond with a clear safety warning.
2. Supply short fraud-awareness tips that the orchestrator appends after actions.
"""
from __future__ import annotations
import random

from .base import Context, Reply

NAME = "Trust & Safety Agent"

_RISK_WORDS = ["otp", "pin", "password", "cvv", "share my", "lottery", "prize",
               "won", "refund", "click this link", "screen share", "anydesk",
               "blocked", "kyc expired", "verify account"]

TIPS = [
    "🔒 Safety tip: SBI will never call or message you asking for your OTP or UPI PIN.",
    "🔒 Safety tip: You enter your PIN only to PAY money — never to RECEIVE it.",
    "🔒 Safety tip: Don't click unknown links or install apps a stranger asks you to.",
    "🔒 Safety tip: When in doubt, stop and contact your branch using the official number.",
]


def is_risky(message: str) -> bool:
    low = message.lower()
    return any(w in low for w in _RISK_WORDS)


def warn(ctx: Context) -> Reply:
    return Reply(
        text=("⚠️ Please be careful. Never share your OTP, UPI PIN, card number, or "
              "password with anyone — not even someone claiming to be from the bank. "
              "The bank never asks for these. If someone is pressuring you, stop and "
              "contact your SBI branch directly. Your safety comes first."),
        agent=NAME,
        suggestions=["Thanks, good to know", "I have a question"],
        events=[("nudge_shown", "", "fraud safety warning")],
    )


def tip() -> str:
    return random.choice(TIPS)
