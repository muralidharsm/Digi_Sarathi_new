"""Profile & Adoption-Gap Agent.

Looks at a customer's usage history and finds (a) digital services they have
NEVER adopted and (b) services they keep starting but dropping. This is what
makes DigiSaarthi *proactive* instead of reactive.
"""
from __future__ import annotations

from .. import config
from .base import Context, Reply

NAME = "Adoption-Gap Agent"

# A sensible order to encourage adoption: payments first, then engagement, then wealth.
PRIORITY = ["upi_payment", "bill_payment", "mobile_recharge",
            "micro_sip", "fixed_deposit", "micro_insurance"]


def find_gaps(ctx: Context) -> list[str]:
    """Services available but never used, in priority order."""
    return [s for s in PRIORITY if ctx.usage.get(s, {}).get("usage_count", 0) == 0]


def top_gap(ctx: Context) -> str | None:
    gaps = find_gaps(ctx)
    return gaps[0] if gaps else None


def proactive_nudge(ctx: Context) -> Reply | None:
    """Generate the opening proactive message shown right after login."""
    gap = top_gap(ctx)
    name = ctx.user.get("name", "there").split()[0]
    if not gap:
        return Reply(
            text=(f"Welcome back, {name}! You're already using SBI's digital "
                  f"services well. Want a quick tip to get even more out of them?"),
            agent=NAME,
            suggestions=["Show me a smart tip", "I have a question"],
        )

    label = config.SERVICE_LABELS[gap]
    pitch = {
        "upi_payment": (f"I noticed you haven't tried {label} yet. It lets you pay "
                        f"anyone in seconds from your phone — no cash, no queue. "
                        f"Shall I guide you through your very first payment, step by step?"),
        "bill_payment": (f"You haven't set up {label} yet. I can help you pay your "
                         f"electricity or mobile bill from home in under a minute. "
                         f"Want me to walk you through it?"),
        "mobile_recharge": (f"Want to skip the shop queue? I can show you how to do a "
                            f"{label} from your phone right now."),
        "micro_sip": (f"You're great with payments! The next smart step is a small "
                      f"{label} — even ₹500 a month grows over time. Shall I explain "
                      f"how it works and help you start one?"),
        "fixed_deposit": (f"Would you like to earn guaranteed interest on your savings "
                          f"with a digital {label}? I can guide you."),
        "micro_insurance": (f"For just a few hundred rupees a year, {label} can protect "
                            f"your family. Want me to explain it simply?"),
    }[gap]

    return Reply(
        text=f"Hello {name}! {pitch}",
        agent=NAME,
        suggestions=[f"Yes, guide me", "Tell me more first", "Maybe later"],
        events=[("nudge_shown", gap, "proactive adoption nudge")],
    )
