"""FAQ Retrieval Agent.

Answers direct questions by retrieving from the SBI knowledge base (RAG) and,
if an LLM is present, summarising. Prevents hallucination by grounding every
answer in verified content.
"""
from __future__ import annotations

from .. import llm
from ..knowledge_base import vectorstore
from .base import Context, Reply

NAME = "FAQ Agent"

SYSTEM = (
    "You are DigiSaarthi's FAQ assistant. Answer ONLY from the provided context. "
    "If the context does not contain the answer, say you will connect them to a "
    "human at their branch. Keep it short and simple."
)


def answer(ctx: Context) -> Reply:
    hits = vectorstore.search(ctx.message, k=2)
    grounded = "\n".join(f"[{h['title']}] {h['text']}" for h in hits)
    fallback = hits[0]["text"] if hits else (
        "I'm not fully sure about that one. It's safest to check with your SBI "
        "branch or the official helpline."
    )
    prompt = (
        f"Question: {ctx.message}\n\nContext:\n{grounded}\n\nAnswer simply:"
    )
    text = llm.generate(prompt, system=SYSTEM, fallback=fallback)
    return Reply(text=text, agent=NAME,
                 suggestions=["Thanks!", "I have another question"])
