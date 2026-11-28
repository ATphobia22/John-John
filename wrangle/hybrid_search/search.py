"""Hybrid search: Reciprocal Rank Fusion (RRF, k=60) over dense
(cosine over stored embeddings) and keyword (FTS5) rankings.

Every hit carries an exact citation:
``source_path p.{page_start}-{page_end} lines {line_start}-{line_end} sha256:{short}``
where ``short`` is the first 12 hex chars of the document SHA-256.
"""

from __future__ import annotations

import math
import re

RRF_K = 60


def _cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def make_citation(block: dict) -> str:
    sha = block.get("document_sha256") or ""
    page_start = block.get("page_start")
    page_end = block.get("page_end")
    page_part = f"p.{page_start}-{page_end} " if page_start is not None else ""
    return (
        f"{block.get('source_path')} "
        f"{page_part}"
        f"lines {block.get('line_start')}-{block.get('line_end')} "
        f"sha256:{sha[:12]}"
    )


def _metadata_value(block: dict, key: str):
    if key in block and block[key] is not None:
        return block[key]
    import json
    raw = block.get("metadata_json")
    if raw:
        try:
            meta = json.loads(raw) if isinstance(raw, str) else raw
            if isinstance(meta, dict):
                return meta.get(key)
        except Exception:
            pass
    return None


def _passes_filters(block: dict, filters: dict | None) -> bool:
    if not filters:
        return True
    if "kind" in filters and filters["kind"] is not None:
        kinds = filters["kind"]
        if isinstance(kinds, str):
            kinds = [kinds]
        if block.get("kind") not in kinds:
            return False
    if filters.get("source_path"):
        if filters["source_path"] not in (block.get("source_path") or ""):
            return False
    # Date range: checked against created_at / date in metadata or document.
    date_from = filters.get("date_from") or filters.get("created_from")
    date_to = filters.get("date_to") or filters.get("created_to")
    if date_from or date_to:
        val = _metadata_value(block, "created_at") or _metadata_value(block, "date")
        if val is None:
            return True  # undated blocks are not excluded by a date filter
        val = str(val)
        if date_from and val < str(date_from):
            return False
        if date_to and val > str(date_to):
            return False
    return True


def vector_search(store, query, embedder, top_k: int = 10, filters=None) -> list[dict]:
    """Dense-only search: cosine of the query embedding vs stored vectors."""
    blocks = [b for b in store.all_blocks() if _passes_filters(b, filters)]
    if not blocks:
        return []
    texts = [b.get("text", "") for b in blocks]
    if hasattr(embedder, "fit") and not getattr(embedder, "is_fitted", True):
        try:
            embedder.fit(texts)
        except Exception:
            pass
    qvec = embedder.embed(query)
    if not any(qvec):
        return []
    scored = []
    for block in blocks:
        vec = store.get_embedding(block["id"]) if hasattr(store, "get_embedding") else None
        if vec is None:
            vec = embedder.embed(block.get("text", ""))
        scored.append({"block": block, "score": _cosine(qvec, vec)})
    scored.sort(key=lambda r: (-r["score"], r["block"]["id"]))
    return scored[:top_k]


def keyword_search(store, query, limit: int = 10, filters=None) -> list[dict]:
    """FTS5-only search; each result is a block dict with ``rank``."""
    results = store.search_fts(query, limit=limit * 5 if limit else 50)
    out = [r for r in results if _passes_filters(r, filters)]
    return out[:limit]


def hybrid_search(store, query, embedder, top_k: int = 10, filters=None) -> list[dict]:
    """RRF fusion of dense and FTS5 rankings.

    Returns a list of ``{block, score_rrf, rank_vector, rank_fts, citation}``,
    ranked by ``score_rrf`` descending and de-duplicated by block id.
    """
    # Dense ranking over all (filtered) blocks.
    dense = vector_search(store, query, embedder,
                          top_k=max(top_k * 5, 50), filters=filters)
    dense_rank = {r["block"]["id"]: i + 1 for i, r in enumerate(dense)}
    # FTS ranking.
    fts = keyword_search(store, query, limit=max(top_k * 5, 50), filters=filters)
    fts_rank = {r["id"]: i + 1 for i, r in enumerate(fts)}

    blocks_by_id = {b["id"]: b for b in store.all_blocks()}
    # Also include any FTS hit (it is a block by construction).
    for r in fts:
        blocks_by_id.setdefault(r["id"], {k: v for k, v in r.items() if k != "rank"})

    fused = []
    for block_id, block in blocks_by_id.items():
        if not _passes_filters(block, filters):
            continue
        rv = dense_rank.get(block_id)
        rf = fts_rank.get(block_id)
        if rv is None and rf is None:
            continue
        score = 0.0
        if rv is not None:
            score += 1.0 / (RRF_K + rv)
        if rf is not None:
            score += 1.0 / (RRF_K + rf)
        fused.append({
            "block": block,
            "score_rrf": round(score, 6),
            "rank_vector": rv,
            "rank_fts": rf,
            "citation": make_citation(block),
        })
    fused.sort(key=lambda r: (-r["score_rrf"], r["block"]["id"]))
    return fused[:top_k]


__all__ = ["hybrid_search", "keyword_search", "vector_search", "make_citation", "RRF_K"]
