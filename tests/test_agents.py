"""Tests for DigiSaarthi's agent brain (no external deps required).

Run:  python -m pytest -q     (or)     python tests/test_agents.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Use a throwaway DB so tests never touch demo data.
from digisaarthi import config
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "test.db")

from digisaarthi.database import seed_data, db
from digisaarthi.orchestrator import Orchestrator
from digisaarthi.knowledge_base import vectorstore
from digisaarthi.agents import safety_agent, adoption_gap_agent
from digisaarthi.agents.base import Context


def setup_function(_=None):
    """Fresh synthetic data before EACH test (isolation)."""
    seed_data.seed(n_random=3, reset=True)


def test_seed_creates_heroes():
    assert db.get_user("SBI1001")["name"].startswith("Lakshmi")
    assert db.get_user("SBI1002") is not None


def test_adoption_gap_detection():
    ctx = Context(user=db.get_user("SBI1001"), usage=db.get_usage("SBI1001"))
    assert adoption_gap_agent.top_gap(ctx) == "upi_payment"  # never used anything
    ctx2 = Context(user=db.get_user("SBI1002"), usage=db.get_usage("SBI1002"))
    assert adoption_gap_agent.top_gap(ctx2) == "micro_sip"   # pays but never invests


def test_proactive_nudge_on_login():
    o = Orchestrator("SBI1001")
    session = {}
    replies = o.greet(session)
    assert replies and "UPI" in replies[0].text
    assert session.get("proposed_service") == "upi_payment"


def test_full_guided_payment_flow():
    o = Orchestrator("SBI1001")
    session = {}
    o.greet(session)
    o.handle("Yes, guide me", session)
    o.handle("Continue", session)
    o.handle("10", session)
    o.handle("Kumar Store", session)
    final = o.handle("Yes, pay now", session)
    texts = " ".join(r.text for r in final)
    assert "Done" in texts                       # transaction completed
    assert session.get("flow") is None           # flow cleared
    assert db.get_usage("SBI1001")["upi_payment"]["usage_count"] >= 1  # adoption recorded
    assert db.event_counts().get("flow_completed", 0) >= 1


def test_consent_cancel_does_not_misfire_on_pay_now():
    # 'pay now' contains the substring 'no' — must NOT be read as a cancel.
    o = Orchestrator("SBI1002")
    session = {}
    o.greet(session)
    assert o._is_affirm("Yes, pay now") is True
    assert o._is_negate("Yes, pay now") is False


def test_safety_guardrail():
    assert safety_agent.is_risky("please share your otp with me") is True
    assert safety_agent.is_risky("how do I pay a bill") is False


def test_faq_uses_knowledge_base():
    hits = vectorstore.search("is upi safe", k=1)
    assert hits and "PIN" in hits[0]["text"].upper() or "pin" in hits[0]["text"]


if __name__ == "__main__":
    passed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            setup_function()
            fn()
            print(f"PASS  {name}")
            passed += 1
    print(f"\n{passed} tests passed.")
