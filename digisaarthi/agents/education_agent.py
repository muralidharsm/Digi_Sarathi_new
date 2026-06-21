"""Education Agent.

Explains a banking concept in simple words. It grounds its answer in the SBI
knowledge base (RAG) and, when an LLM is available, rephrases it to match the
customer's literacy level. Without an LLM it returns the retrieved plain-language
chunk directly (already written simply).
"""
from __future__ import annotations

from .. import llm
from ..knowledge_base import vectorstore
from .base import Context, Reply

NAME = "Education Agent"

SYSTEM = (
    "You are DigiSaarthi, a warm, patient banking guide for first-time digital "
    "banking users in India. Explain in very simple, short sentences. Avoid jargon. "
    "Be encouraging and never condescending."
)


def explain(ctx: Context, topic: str | None = None) -> Reply:
    query = topic or ctx.message
    hits = vectorstore.search(query, k=2)
    grounded = "\n".join(h["text"] for h in hits)

    fallback = hits[0]["text"] if hits else (
        "I can help you understand any SBI digital service. What would you like to know?"
    )
    prompt = (
        f"A customer asks: \"{query}\".\n"
        f"Use ONLY this verified information to answer simply in 3-4 short sentences:\n"
        f"{grounded}"
    )
    text = llm.generate(prompt, system=SYSTEM, fallback=fallback)

    return Reply(
        text=text,
        agent=NAME,
        suggestions=["Okay, guide me through it", "I have another question"],
    )
