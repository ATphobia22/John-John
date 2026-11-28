"""Local TF-IDF embedder (NOT a neural / BGE embedder).

Deterministic, offline, stdlib-only. Tokens are hashed into a fixed
number of buckets (``dim``) with SHA-256, document frequencies are
counted at ``fit`` time, and each text is embedded as its TF-IDF vector
over those buckets, L2-normalised. The same text always yields the same
vector; there is no model download and no network access.

This is a sparse lexical representation, not a semantic neural
embedding: it is used here as a local stand-in until a real embedding
model is provisioned deliberately.
"""

from __future__ import annotations

import hashlib
import math
import os
import re

DIM = 512

_TOKEN = re.compile(r"[A-Za-z0-9_]+")


def _bucket(token: str, dim: int) -> int:
    return int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16) % dim


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text or "")]


def optional_sentence_transformer_available() -> bool:
    """True only if ``sentence_transformers`` is importable AND a local
    model directory already exists on disk. Never downloads anything."""
    try:
        import sentence_transformers  # noqa: F401
    except Exception:
        return False
    candidates = []
    for env in ("SENTENCE_TRANSFORMERS_HOME", "HF_HOME", "TRANSFORMERS_CACHE"):
        v = os.environ.get(env)
        if v:
            candidates.append(v)
    candidates.append(os.path.expanduser("~/.cache/torch/sentence_transformers"))
    candidates.append(os.path.expanduser("~/.cache/huggingface/hub"))
    candidates.append(os.path.join(os.getcwd(), "models"))
    for base in candidates:
        try:
            if os.path.isdir(base) and any(
                os.path.isdir(os.path.join(base, name)) for name in os.listdir(base)
            ):
                return True
        except OSError:
            continue
    return False


class LocalTfidfEmbedder:
    """Deterministic offline TF-IDF embedder over hashed token buckets.

    ``dim`` defaults to 512. Call :meth:`fit` on a corpus before
    embedding for meaningful IDF weights; without ``fit`` every token
    gets IDF 1.0 (still deterministic and normalised).
    """

    def __init__(self, dim: int = DIM):
        self.dim = int(dim)
        self._idf: list[float] | None = None
        self._n_docs = 0

    @property
    def is_fitted(self) -> bool:
        return self._idf is not None

    def fit(self, texts) -> "LocalTfidfEmbedder":
        texts = list(texts or [])
        n = len(texts)
        self._n_docs = n
        df = [0] * self.dim
        for text in texts:
            seen = set()
            for tok in _tokens(text):
                b = _bucket(tok, self.dim)
                if b not in seen:
                    seen.add(b)
                    df[b] += 1
        # Smoothed IDF: log((N+1)/(df+1)) + 1, always >= 1 for unseen terms
        # in the sense that df=0 gives log(N+1)+1; fitted buckets use this.
        self._idf = [math.log((n + 1) / (d + 1)) + 1.0 for d in df]
        return self

    def _idf_for(self, bucket: int) -> float:
        if self._idf is None:
            return 1.0
        return self._idf[bucket]

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = _tokens(text)
        if not tokens:
            return vec  # empty text -> zero vector
        tf: dict[int, int] = {}
        for tok in tokens:
            b = _bucket(tok, self.dim)
            tf[b] = tf.get(b, 0) + 1
        for b, count in tf.items():
            vec[b] = count * self._idf_for(b)
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]

    def embed_many(self, texts) -> list[list[float]]:
        return [self.embed(t) for t in (texts or [])]


__all__ = ["LocalTfidfEmbedder", "optional_sentence_transformer_available", "DIM"]
