"""Orchestrator Agent — DigiSaarthi's brain.

Responsibilities (a real perceive -> reason -> plan -> act loop):
  1. Perceive: load the customer's profile + usage, read the message.
  2. Reason : detect intent and the service in question; check for active flows.
  3. Plan   : route to the right specialist agent(s).
  4. Act    : run guided actions, then layer in safety tips and a next-best
              recommendation, and persist adoption events.

The routing logic is plain, reliable Python so it runs with no external deps.
An optional LangGraph wrapper (`as_langgraph`) is provided for those who want to
visualise/extend it as a graph; it degrades gracefully if LangGraph is absent.
"""
from __future__ import annotations

import re as _re

from . import config
from .database import db
from .agents import (
    adoption_gap_agent,
    education_agent,
    faq_agent,
    guided_action_agent as guided,
    recommendation_agent,
    safety_agent,
)
from .agents.base import Context, Reply

AFFIRM = ("yes", "ok", "okay", "sure", "start", "guide", "continue", "proceed",
          "go ahead", "show me", "let's", "lets", "set it up", "set up", "yeah",
          "ready", "do it", "pay now", "pay it")
NEGATE = ("no", "not now", "later", "maybe later", "cancel", "stop", "skip")

# Map keywords -> a tracked digital service.
SERVICE_KEYWORDS = {
    "upi_payment": ["upi", "pay ", "payment", "send money", "transfer", "scan"],
    "bill_payment": ["bill", "electricity", "electric", "water bill", "dth", "gas bill"],
    "mobile_recharge": ["recharge", "top up", "topup", "talktime"],
    "micro_sip": ["sip", "invest", "mutual fund", "grow my money", "savings grow"],
    "fixed_deposit": ["fixed deposit", "fd ", " fd", "deposit"],
    "micro_insurance": ["insurance", "insure", "cover", "policy"],
}

LEARN_HINTS = ("what", "how", "why", "explain", "is it safe", "safe", "tell me",
               "?", "mean", "risk")


class Orchestrator:
    def __init__(self, user_id: str):
        self.user_id = user_id

    # ----------------------------------------------------------- helpers
    def _context(self, message: str, session: dict) -> Context:
        user = db.get_user(self.user_id) or {"name": "Customer", "language": "en"}
        return Context(
            user=user,
            usage=db.get_usage(self.user_id),
            message=message,
            language=user.get("language", "en"),
            session=session,
        )

    def _persist(self, reply: Reply) -> None:
        for event_type, service, detail in reply.events:
            db.log_event(self.user_id, event_type, service or "", detail or "")

    @staticmethod
    def _detect_service(msg: str) -> str | None:
        low = " " + msg.lower() + " "
        for service, kws in SERVICE_KEYWORDS.items():
            if any(kw in low for kw in kws):
                return service
        return None

    @staticmethod
    def _words(msg: str) -> set[str]:
        return set(_re.findall(r"[a-z']+", msg.lower()))

    @staticmethod
    def _is_affirm(msg: str) -> bool:
        low = msg.lower()
        words = Orchestrator._words(msg)
        affirm_words = {"yes", "ok", "okay", "sure", "start", "guide", "continue",
                        "proceed", "yeah", "ready", "lets", "let's"}
        affirm_phrases = ("go ahead", "show me", "let's", "set it up", "set up",
                          "do it", "pay now", "pay it", "guide me")
        neg = Orchestrator._is_negate(msg)
        return (bool(words & affirm_words) or any(p in low for p in affirm_phrases)) and not neg

    @staticmethod
    def _is_negate(msg: str) -> bool:
        low = msg.lower()
        words = Orchestrator._words(msg)
        neg_words = {"no", "cancel", "stop", "skip", "later", "dont", "don't"}
        return bool(words & neg_words) or any(p in low for p in ("not now", "maybe later"))

    @staticmethod
    def _wants_to_learn(msg: str) -> bool:
        low = msg.lower()
        return any(h in low for h in LEARN_HINTS)

    # ----------------------------------------------------------- greeting (login)
    def greet(self, session: dict) -> list[Reply]:
        """Proactive opening message right after the customer logs in."""
        ctx = self._context("", session)
        nudge = adoption_gap_agent.proactive_nudge(ctx)
        gap = adoption_gap_agent.top_gap(ctx)
        if gap:
            session["proposed_service"] = gap
        self._persist(nudge)
        return [nudge]

    # ----------------------------------------------------------- main turn
    def handle(self, message: str, session: dict) -> list[Reply]:
        ctx = self._context(message, session)
        replies: list[Reply] = []

        # (0) Safety always comes first.
        if safety_agent.is_risky(message):
            r = safety_agent.warn(ctx)
            self._persist(r)
            return [r]

        # (1) Continue an active guided flow.
        if session.get("flow"):
            r = guided.continue_flow(ctx)
            self._persist(r)
            session["flow"] = r.flow  # may be None (finished/cancelled)
            replies.append(r)
            if r.done_flow:
                replies += self._after_completion(ctx, session)
            return replies

        proposed = session.get("proposed_service")

        # (2) User accepts a proposed service -> start its guided flow.
        if proposed and self._is_affirm(message) and guided.can_handle(proposed):
            session.pop("proposed_service", None)
            r = guided.start_flow(ctx, proposed)
            self._persist(r)
            session["flow"] = r.flow
            return [r]

        # (3) User declines a proposal.
        if proposed and self._is_negate(message):
            session.pop("proposed_service", None)
            return [Reply(
                text="That's perfectly fine. I'm here whenever you're ready. "
                     "Is there anything you'd like to ask?",
                agent="Orchestrator Agent",
                suggestions=["What is UPI?", "How is it safe?"],
            )]

        # (4) "Tell me more" about a proposal -> educate, keep the proposal alive.
        if proposed and ("more" in message.lower() or self._wants_to_learn(message)
                         and self._detect_service(message) is None):
            r = education_agent.explain(ctx, topic=config.SERVICE_LABELS.get(proposed, proposed))
            r.suggestions = ["Okay, guide me", "Maybe later"]
            self._persist(r)
            return [r]

        # (5) A service is mentioned explicitly.
        service = self._detect_service(message)
        if service:
            if self._wants_to_learn(message) or not guided.can_handle(service):
                r = education_agent.explain(ctx, topic=config.SERVICE_LABELS[service])
                if guided.can_handle(service):
                    session["proposed_service"] = service
                    r.suggestions = ["Yes, guide me", "I have another question"]
                self._persist(r)
                return [r]
            # wants to act on a service that has a flow
            r = guided.start_flow(ctx, service)
            self._persist(r)
            session["flow"] = r.flow
            return [r]

        # (6) Generic question -> FAQ (RAG).
        if self._wants_to_learn(message):
            r = faq_agent.answer(ctx)
            self._persist(r)
            return [r]

        # (7) Greetings / acknowledgements / fallback.
        low = message.lower()
        if any(g in low for g in ("hi", "hello", "hey", "vanakkam", "namaste")):
            name = ctx.user.get("name", "there").split()[0]
            return [Reply(text=f"Hello {name}! I'm DigiSaarthi, your personal banking guide. "
                               f"I can teach you digital banking and do tasks together with you. "
                               f"What would you like to do?",
                          agent="Orchestrator Agent",
                          suggestions=["Teach me UPI", "Pay a bill", "Start a small investment"])]
        if any(t in low for t in ("thank", "thanks", "great", "nice")):
            return [Reply(text="You're welcome! Taking the first step is the hardest part, "
                               "and you did it. 🙂 Anything else?",
                          agent="Orchestrator Agent",
                          suggestions=["What's next?", "No, I'm done"])]

        # default -> try to answer via FAQ
        r = faq_agent.answer(ctx)
        self._persist(r)
        return [r]

    # ----------------------------------------------------------- post-completion
    def _after_completion(self, ctx: Context, session: dict) -> list[Reply]:
        """After a flow finishes: mark adoption, add a safety tip + recommend next."""
        # Recover which service was just completed from the latest event.
        completed = None
        try:
            with db.connect() as conn:
                row = conn.execute(
                    "SELECT service FROM adoption_events "
                    "WHERE user_id=? AND event_type='flow_completed' "
                    "ORDER BY id DESC LIMIT 1", (self.user_id,)).fetchone()
                completed = row["service"] if row else None
        except Exception:
            completed = None

        out: list[Reply] = []
        if completed:
            db.increment_usage(self.user_id, completed)
            # refresh usage in context so the recommender sees the new adoption
            ctx.usage = db.get_usage(self.user_id)

        # safety tip
        out.append(Reply(text=safety_agent.tip(), agent=safety_agent.NAME))

        # next-best recommendation
        rec = recommendation_agent.recommend(ctx, just_completed=completed)
        if rec:
            self._persist(rec)
            session["proposed_service"] = rec.events[0][1] if rec.events else None
            out.append(rec)
        return out


# ----------------------------------------------------------- optional LangGraph
def as_langgraph(user_id: str):
    """Expose the orchestrator as a single-node LangGraph (optional).

    Returns a compiled graph if langgraph is installed, else None. The graph
    wraps `Orchestrator.handle`, so behaviour is identical; this is purely for
    teams who want to visualise/extend the flow as a graph.
    """
    try:
        from langgraph.graph import StateGraph, END
        from typing import TypedDict
    except Exception:
        return None

    orch = Orchestrator(user_id)

    class S(TypedDict):
        message: str
        session: dict
        replies: list

    def supervisor(state: S) -> S:
        state["replies"] = orch.handle(state["message"], state["session"])
        return state

    g = StateGraph(S)
    g.add_node("supervisor", supervisor)
    g.set_entry_point("supervisor")
    g.add_edge("supervisor", END)
    return g.compile()
