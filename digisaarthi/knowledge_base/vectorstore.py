"""Retrieval over the SBI knowledge base (RAG).

Preferred path: ChromaDB + sentence-transformers (semantic search).
Fallback path: a pure-Python keyword/overlap retriever (zero dependencies),
so the FAQ and Education agents still work without any ML libraries installed.
"""
from __future__ import annotations
import re

from .. import config

# ------------------------------------------------------------- load chunks
def _load_chunks() -> list[dict]:
    text = config.KB_DOC.read_text(encoding="utf-8")
    chunks = []
    current_title, current_body = None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if current_title:
                chunks.append({"title": current_title,
                               "text": " ".join(current_body).strip()})
            current_title = line[3:].strip()
            current_body = []
        elif line.startswith("#") or line.startswith(">"):
            continue
        else:
            current_body.append(line.strip())
    if current_title:
        chunks.append({"title": current_title,
                       "text": " ".join(current_body).strip()})
    return [c for c in chunks if c["text"]]


_CHUNKS = _load_chunks()
_STOP = set("a an the is are do does how what i my your you to of and or in on for "
            "with can it me used use using when if no yes".split())


def _tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in _STOP and len(w) > 2}


# ------------------------------------------------------------- Chroma backend
class _ChromaBackend:
    def __init__(self):
        import chromadb
        from chromadb.utils import embedding_functions
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        self.col = client.get_or_create_collection("sbi_kb", embedding_function=ef)
        if self.col.count() == 0:
            self.col.add(
                ids=[f"c{i}" for i in range(len(_CHUNKS))],
                documents=[c["text"] for c in _CHUNKS],
                metadatas=[{"title": c["title"]} for c in _CHUNKS],
            )

    def search(self, query: str, k: int = 2) -> list[dict]:
        res = self.col.query(query_texts=[query], n_results=k)
        out = []
        for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
            out.append({"title": meta.get("title", ""), "text": doc})
        return out


# ------------------------------------------------------------- keyword fallback
class _KeywordBackend:
    def search(self, query: str, k: int = 2) -> list[dict]:
        q = _tokens(query)
        scored = []
        for c in _CHUNKS:
            overlap = len(q & _tokens(c["title"] + " " + c["text"]))
            title_bonus = 2 * len(q & _tokens(c["title"]))
            scored.append((overlap + title_bonus, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for s, c in scored[:k] if s > 0] or [scored[0][1]]


# ------------------------------------------------------------- public API
_backend = None
_backend_name = "keyword"


def _get_backend():
    global _backend, _backend_name
    if _backend is not None:
        return _backend
    try:
        _backend = _ChromaBackend()
        _backend_name = "chromadb"
    except Exception:
        _backend = _KeywordBackend()
        _backend_name = "keyword"
    return _backend


def search(query: str, k: int = 2) -> list[dict]:
    """Return the top-k most relevant knowledge-base chunks."""
    return _get_backend().search(query, k=k)


def backend_name() -> str:
    _get_backend()
    return _backend_name


def build():
    """Force-build the vector store (called by the setup script)."""
    bk = _get_backend()
    print(f"Knowledge base ready: {len(_CHUNKS)} chunks via '{backend_name()}' backend.")
    return bk


if __name__ == "__main__":
    build()
    for hit in search("how do I pay with upi", k=2):
        print("-", hit["title"])
