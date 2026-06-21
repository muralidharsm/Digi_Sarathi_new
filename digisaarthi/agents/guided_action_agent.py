"""Guided Action Agent — the agentic core of DigiSaarthi.

Instead of only answering questions, this agent *does the task with the user*:
it runs a short, consent-driven state machine that walks a hesitant customer
through their first transaction step by step, then completes it in the simulated
banking sandbox. Each step asks for one small thing and always waits for consent
before performing the action.

Flow state lives in `ctx.session["flow"] = {service, idx, data}` so it survives
across chat turns.
"""
from __future__ import annotations
import re

from .. import banking_sandbox as sandbox
from .. import config
from .base import Context, Reply

NAME = "Guided Action Agent"


def _money(text: str) -> float | None:
    m = re.search(r"\d+(?:\.\d+)?", text.replace(",", ""))
    return float(m.group()) if m else None


# Each flow is a list of steps. Step kinds:
#   info    -> show a message, advance on any reply
#   input   -> ask for a value, store under 'key' (parser optional)
#   consent -> require a yes before the action; 'no' cancels (drop-off)
#   action  -> run sandbox(data) and finish
def _flows() -> dict[str, list[dict]]:
    return {
        "upi_payment": [
            {"kind": "info",
             "prompt": ("Wonderful — let's make your very first UPI payment together. "
                        "It's completely safe, and I'll guide you at every step. Ready?"),
             "suggestions": ["Yes, let's start"]},
            {"kind": "input", "key": "amount", "parser": "money",
             "prompt": ("Step 1 of 3 — How much would you like to send? "
                        "Let's keep it small for your first time, like ₹10."),
             "suggestions": ["₹10", "₹50"]},
            {"kind": "input", "key": "payee", "parser": "text",
             "prompt": ("Step 2 of 3 — Who are you paying? Type a name or shop, "
                        "for example 'Kumar Store'."),
             "suggestions": ["Kumar Store"]},
            {"kind": "consent",
             "prompt": ("Step 3 of 3 — You're about to send ₹{amount} to {payee}. "
                        "In the app you'd now enter your secret UPI PIN — remember, "
                        "never share that PIN with anyone. Shall I complete the payment?"),
             "suggestions": ["Yes, pay now", "Cancel"]},
            {"kind": "action",
             "run": lambda d: sandbox.make_upi_payment(d["amount"], d["payee"])},
        ],
        "bill_payment": [
            {"kind": "info",
             "prompt": ("Let's pay a bill from home — no queue needed. I'll help you. Ready?"),
             "suggestions": ["Yes, let's start"]},
            {"kind": "input", "key": "biller", "parser": "text",
             "prompt": "Step 1 of 3 — Which bill? For example 'Electricity' or 'Mobile'.",
             "suggestions": ["Electricity", "Mobile"]},
            {"kind": "input", "key": "amount", "parser": "money",
             "prompt": "Step 2 of 3 — What is the bill amount? For example ₹450.",
             "suggestions": ["₹450"]},
            {"kind": "consent",
             "prompt": ("Step 3 of 3 — Pay the {biller} bill of ₹{amount} now? "
                        "Tip: you can also set auto-pay so this happens on time every month."),
             "suggestions": ["Yes, pay it", "Cancel"]},
            {"kind": "action",
             "run": lambda d: sandbox.pay_bill(d["biller"], d["amount"])},
        ],
        "mobile_recharge": [
            {"kind": "info",
             "prompt": "Let's recharge your mobile in a few taps. Ready?",
             "suggestions": ["Yes, let's start"]},
            {"kind": "input", "key": "number", "parser": "text",
             "prompt": "Step 1 of 2 — Which mobile number? (You can type any 10 digits to try.)",
             "suggestions": ["9876543210"]},
            {"kind": "input", "key": "amount", "parser": "money",
             "prompt": "Step 2 of 2 — Recharge amount? For example ₹199.",
             "suggestions": ["₹199"]},
            {"kind": "consent",
             "prompt": "Recharge {number} with ₹{amount}?",
             "suggestions": ["Yes", "Cancel"]},
            {"kind": "action",
             "run": lambda d: sandbox.recharge(d["number"], d["amount"])},
        ],
        "micro_sip": [
            {"kind": "info",
             "prompt": ("Great choice! A SIP invests a small amount every month and "
                        "grows over time. You can pause or stop any time. Shall we set one up?"),
             "suggestions": ["Yes, set it up"]},
            {"kind": "input", "key": "amount", "parser": "money",
             "prompt": ("Step 1 of 2 — How much per month? Many beginners start at ₹500."),
             "suggestions": ["₹500", "₹1000"]},
            {"kind": "consent",
             "prompt": ("Step 2 of 2 — Start a monthly SIP of ₹{amount} in the "
                        "SBI Balanced Advantage Fund? It carries some market risk, so "
                        "only invest money you won't need for emergencies."),
             "suggestions": ["Yes, start my SIP", "Cancel"]},
            {"kind": "action",
             "run": lambda d: sandbox.start_sip(d["amount"])},
        ],
    }


FLOWS = _flows()


def can_handle(service: str) -> bool:
    return service in FLOWS


def _format(prompt: str, data: dict) -> str:
    try:
        return prompt.format(**{k: (f"{v:.0f}" if isinstance(v, float) else v)
                                for k, v in data.items()})
    except Exception:
        return prompt


def _present(service: str, idx: int, data: dict) -> Reply:
    step = FLOWS[service][idx]
    return Reply(text=_format(step["prompt"], data), agent=NAME,
                 suggestions=step.get("suggestions", []),
                 flow={"service": service, "idx": idx, "data": data})


def start_flow(ctx: Context, service: str) -> Reply:
    r = _present(service, 0, {})
    r.events = [("flow_started", service, "guided flow started")]
    return r


def continue_flow(ctx: Context) -> Reply:
    flow = ctx.session.get("flow")
    service, idx, data = flow["service"], flow["idx"], dict(flow["data"])
    steps = FLOWS[service]
    step = steps[idx]
    msg = ctx.message.strip()
    low = msg.lower()

    # ---- handle the current step based on its kind ----
    if step["kind"] == "info":
        idx += 1

    elif step["kind"] == "input":
        if step.get("parser") == "money":
            val = _money(msg)
            if val is None or val <= 0:
                r = _present(service, idx, data)
                r.text = "Please type just the amount as a number, like 50. " + r.text
                return r
            data[step["key"]] = val
        else:
            if not msg:
                return _present(service, idx, data)
            data[step["key"]] = msg.replace("₹", "").strip().title()
        idx += 1

    elif step["kind"] == "consent":
        cancel_words = {"no", "cancel", "stop", "later", "back", "dont", "don't"}
        words = set(re.findall(r"[a-z']+", low))
        if (words & cancel_words) or "not now" in low:
            return Reply(
                text=("No problem — we'll stop here. You did nothing wrong, and we can "
                      "try again whenever you feel ready. 🙂"),
                agent=NAME,
                suggestions=["Actually, let's continue", "Ask a question"],
                flow=None,
                events=[("dropped_off", service, "user cancelled at consent")],
            )
        idx += 1  # consent given -> move to action

    # ---- if the next step is an action, run it and finish ----
    if idx < len(steps) and steps[idx]["kind"] == "action":
        result = steps[idx]["run"](data)
        label = config.SERVICE_LABELS.get(service, service)
        if result.get("ok"):
            text = (f"✅ Done! {result['message']} "
                    f"(Ref: {result['reference']})\n\n"
                    f"See? You just completed it yourself. You've now used "
                    f"{label} — I'm proud of you!")
            return Reply(
                text=text, agent=NAME,
                suggestions=["That was easy!", "What's next?"],
                flow=None, done_flow=True,
                events=[("flow_completed", service, result["reference"])],
            )
        return Reply(text="Something went wrong, but your money is safe. Let's try again.",
                     agent=NAME, flow=None,
                     events=[("dropped_off", service, "sandbox error")])

    # ---- otherwise present the next step ----
    if idx >= len(steps):
        return Reply(text="All done!", agent=NAME, flow=None)
    return _present(service, idx, data)
