"""Dependency-free TF-IDF retrieval over resumes (RAG search tool, Milestone 2)."""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from .fs_tools import _root, load_candidate

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#./]*")
_STOP = {"the", "and", "for", "with", "that", "this", "from", "have", "has", "are", "was", "using", "built"}


def tokenize(text: str) -> list[str]:
    tokens = (t.rstrip("./") for t in _TOKEN.findall(text.lower()))
    return [t for t in tokens if len(t) > 1 and t not in _STOP]


class ResumeIndex:
    def __init__(self, docs: dict[str, str]):
        counts = {cid: Counter(tokenize(text)) for cid, text in docs.items()}
        df: Counter = Counter()
        for c in counts.values():
            df.update(c.keys())
        n = len(docs)
        self.idf = {t: math.log((1 + n) / (1 + d)) + 1 for t, d in df.items()}
        self.vectors = {cid: self._vector(c) for cid, c in counts.items()}

    def _vector(self, counter: Counter) -> dict[str, float]:
        vec = {t: (1 + math.log(f)) * self.idf.get(t, 0.0) for t, f in counter.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def similarities(self, query: str) -> dict[str, float]:
        q = self._vector(Counter(t for t in tokenize(query) if t in self.idf))
        return {cid: sum(w * vec.get(t, 0.0) for t, w in q.items()) for cid, vec in self.vectors.items()}


_CACHE: dict[tuple, ResumeIndex] = {}


def get_index(resume_dir: str | Path | None = None) -> ResumeIndex:
    root = _root(resume_dir)
    files = sorted(root.glob("*.txt"))
    signature = (str(root.resolve()), len(files), max((f.stat().st_mtime_ns for f in files), default=0))
    if signature not in _CACHE:
        _CACHE.clear()
        _CACHE[signature] = ResumeIndex({f.stem: f.read_text(encoding="utf-8") for f in files})
    return _CACHE[signature]


def rag_search(query: str, k: int = 10, resume_dir: str | Path | None = None) -> list[dict]:
    """Top-k resumes ranked by TF-IDF cosine similarity to the query."""
    sims = get_index(resume_dir).similarities(query)
    ranked = sorted(sims.items(), key=lambda kv: kv[1], reverse=True)[:k]
    return [
        {"id": cid, "name": (c := load_candidate(cid, resume_dir))["name"], "score": round(s, 4), "snippet": c["summary"]}
        for cid, s in ranked
    ]
