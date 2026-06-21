"""Recommendation Agent.

After a customer succeeds at one service, this agent suggests the next-best
service to adopt — driving gentle, well-timed cross-sell without pressure.
"""
from __future__ import annotations

from .. import config
from .base import Context, Reply
from . import adoption_gap_agent

NAME = "Recommendation Agent"

# What naturally comes next after adopting a given service.
NEXT = {
    "upi_payment": "bill_payment",
    "bill_payment": "micro_sip",
    "mobile_recharge": "upi_payment",
    "micro_sip": "micro_insurance",
    "fixed_deposit": "micro_sip",
    "micro_insurance": "fixed_deposit",
}


def recommend(ctx: Context, just_completed: str | None = None) -> Reply | None:
    # Prefer the natural next step; fall back to the top remaining gap.
    candidate = NEXT.get(just_completed) if just_completed else None
    gaps = adoption_gap_agent.find_gaps(ctx)
    if candidate not in gaps:
        candidate = gaps[0] if gaps else None
    if not candidate:
        return None

    label = config.SERVICE_LABELS[candidate]
    pitch = {
        "bill_payment": f"Now that paying is easy, want to try paying a bill the same way?",
        "micro_sip": f"You're doing great with payments. A small monthly investment ({label}) could be your next smart step.",
        "micro_insurance": f"Would you like to protect your family with low-cost {label}?",
        "fixed_deposit": f"Want your savings to earn guaranteed interest with a {label}?",
        "upi_payment": f"Shall we set up {label} so you can pay anyone instantly?",
        "mobile_recharge": f"Want to learn quick {label} from your phone too?",
    }.get(candidate, f"Would you like to explore {label} next?")

    return Reply(
        text=pitch, agent=NAME,
        suggestions=["Yes, show me", "Not now"],
        events=[("recommended", candidate, "next-best service")],
    )
