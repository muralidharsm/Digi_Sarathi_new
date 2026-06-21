"""LLM layer.

`generate()` returns natural-language text. It tries a local Ollama server
first (free, open-source, no API key). If Ollama is unavailable, it returns a
clean templated response so DigiSaarthi keeps working with zero AI setup.

The *agentic behaviour* (gap detection, routing, guided multi-step flows,
recommendations, safety) is all real Python and does NOT depend on the LLM.
The LLM only makes the prose nicer.
"""
from __future__ import annotations
import json
import urllib.request
import urllib.error

from . import config

_OLLAMA_OK: bool | None = None  # cached availability check


def _ollama_available() -> bool:
    global _OLLAMA_OK
    if config.USE_LLM == "off":
        return False
    if _OLLAMA_OK is not None:
        return _OLLAMA_OK
    try:
        req = urllib.request.Request(config.OLLAMA_HOST + "/api/tags")
        with urllib.request.urlopen(req, timeout=1.5) as r:
            _OLLAMA_OK = r.status == 200
    except Exception:
        _OLLAMA_OK = False
    return _OLLAMA_OK


def _ollama_generate(prompt: str, system: str = "") -> str:
    payload = {
        "model": config.OLLAMA_MODEL,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0.4},
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        config.OLLAMA_HOST + "/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.loads(r.read().decode())
    return body.get("response", "").strip()


def generate(prompt: str, system: str = "", fallback: str = "") -> str:
    """Generate a response. Uses Ollama if available, else `fallback`."""
    if _ollama_available():
        try:
            out = _ollama_generate(prompt, system)
            if out:
                return out
        except Exception:
            pass
    return fallback or prompt


def is_live() -> bool:
    """True when a real LLM is wired up (useful for showing a badge in the UI)."""
    return _ollama_available()
