"""Deterministic clustering of chunks.

Similarity between two chunks is
``semantic_weight * cosine(embedding) + structural_weight * Jaccard(structural tokens)``.
Clustering is greedy connected-components: all pairwise similarities are
sorted descending and pairs at/above ``threshold`` are merged with a
union-find, so results are fully deterministic for a given input order.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from .labels import make_label, make_summary

_WORD = re.compile(r"[A-Za-z0-9_]+")

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "it", "this", "that", "by",
    "as", "at", "from", "into", "about", "over", "under", "after", "before",
    "not", "no", "but", "if", "then", "than", "so", "such", "its", "their",
    "they", "he", "she", "we", "you", "i", "his", "her", "our", "your",
    "can", "could", "will", "would", "should", "may", "might", "has", "have",
    "had", "do", "does", "did", "which", "who", "whom", "what", "when",
    "where", "how", "all", "any", "each", "more", "most", "other", "some",
    "also", "only", "very", "just", "per", "via", "use", "used", "using",
}


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _WORD.findall(text or "")]


def _token_set(text: str) -> set[str]:
    return set(_tokens(text))


def _structural_tokens(chunk: dict) -> set[str]:
    sig = chunk.get("structural_signature") or {}
    toks: set[str] = set()
    for t in sig.get("heading_tokens") or []:
        toks.add(str(t).lower())
    for t in sig.get("table_columns") or []:
        toks.update(_tokens(str(t)))
    for t in sig.get("code_symbols") or []:
        toks.update(_tokens(str(t)))
    if not toks:
        toks.update(_tokens(" ".join(chunk.get("heading_path") or [])))
    return toks


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _pairwise_cosine(vectors) -> list[list[float]]:
    n = len(vectors)
    mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        mat[i][i] = 1.0
        for j in range(i + 1, n):
            c = _cosine(vectors[i], vectors[j])
            mat[i][j] = mat[j][i] = c
    return mat


def _silhouette(cosine_mat, labels) -> float:
    """Mean silhouette over cosine distance (1 - cosine), in [-1, 1].
    Returns 0.0 when there are fewer than 2 clusters."""
    n = len(labels)
    uniq = set(labels)
    if n < 2 or len(uniq) < 2:
        return 0.0
    scores = []
    for i in range(n):
        same = [j for j in range(n) if j != i and labels[j] == labels[i]]
        other = [j for j in range(n) if labels[j] != labels[i]]
        if not same or not other:
            continue
        a = sum(1.0 - cosine_mat[i][j] for j in same) / len(same)
        # b = smallest mean distance to any other single cluster
        b = min(
            sum(1.0 - cosine_mat[i][j] for j in range(n) if labels[j] == c) / max(1, sum(1 for j in range(n) if labels[j] == c))
            for c in uniq if c != labels[i]
        )
        denom = max(a, b)
        scores.append((b - a) / denom if denom > 0 else 0.0)
    if not scores:
        return 0.0
    return max(-1.0, min(1.0, sum(scores) / len(scores)))


def _coherence(cosine_mat, labels) -> float:
    """Mean intra-cluster cosine similarity (0.0 if no multi-member cluster)."""
    vals = []
    for c in set(labels):
        idx = [i for i, lab in enumerate(labels) if lab == c]
        if len(idx) < 2:
            continue
        pairs = [cosine_mat[i][j] for a, i in enumerate(idx) for j in idx[a + 1:]]
        if pairs:
            vals.append(sum(pairs) / len(pairs))
    return sum(vals) / len(vals) if vals else 0.0


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            # Deterministic: smaller root wins.
            self.parent[max(ra, rb)] = min(ra, rb)


def _top_terms(chunks: list[dict], top_n: int = 5) -> list[str]:
    counts: Counter = Counter()
    for ch in chunks:
        for tok in _tokens(ch.get("text", "")):
            if tok not in STOPWORDS and len(tok) > 1:
                counts[tok] += 1
    # Deterministic tie-break: count desc, then term asc.
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [t for t, _ in ranked[:top_n]]


def _extract_imports_calls(chunk: dict) -> set[str]:
    """Identifiers a code chunk imports or calls (for depends_on edges)."""
    if chunk.get("kind") != "code":
        return set()
    text = chunk.get("text", "") or ""
    names: set[str] = set()
    names.update(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][\w\.]*)", text, re.M))
    names.update(re.findall(r"import\s+([A-Za-z_][A-Za-z0-9_]*)", text))
    sig = chunk.get("structural_signature") or {}
    names.update(str(s).lower() for s in sig.get("code_symbols") or [])
    # Called identifiers: word followed by "("
    names.update(t.lower() for t in re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(", text))
    return {n for n in names if n and n not in STOPWORDS}


def cluster_chunks(chunks, embedder, semantic_weight=0.7, structural_weight=0.3,
                   threshold=0.55) -> dict:
    """Cluster chunks; return ``{clusters, edges, metrics}``.

    ``clusters``: [{id, label, summary, member_chunk_ids, member_sources, size}]
    ``edges``: [{source_chunk_id, target_chunk_id, relation, score}] with
    relation in {version_of, supplements, depends_on}.
    ``metrics``: {silhouette_score, coherence}.
    """
    chunks = list(chunks or [])
    if not chunks:
        return {"clusters": [], "edges": [],
                "metrics": {"silhouette_score": 0.0, "coherence": 0.0}}
    texts = [c.get("text", "") for c in chunks]
    if hasattr(embedder, "fit"):
        try:
            embedder.fit(texts)
        except Exception:
            pass
    vectors = embedder.embed_many(texts) if hasattr(embedder, "embed_many") else [embedder.embed(t) for t in texts]
    n = len(chunks)
    cosine_mat = _pairwise_cosine(vectors)
    struct = [_structural_tokens(c) for c in chunks]
    text_sets = [_token_set(c.get("text", "")) for c in chunks]

    # Pairwise combined similarity, sorted desc (deterministic tie-break).
    pairs: list[tuple[float, int, int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            sim = (semantic_weight * cosine_mat[i][j]
                   + structural_weight * _jaccard(struct[i], struct[j]))
            pairs.append((sim, i, j))
    pairs.sort(key=lambda p: (-p[0], p[1], p[2]))

    uf = _UnionFind(n)
    for sim, i, j in pairs:
        if sim >= threshold:
            uf.union(i, j)

    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(uf.find(i), []).append(i)
    # Deterministic cluster order: largest first, then first member index.
    ordered = sorted(groups.values(), key=lambda g: (-len(g), g[0]))

    clusters = []
    labels = [None] * n
    for ci, members in enumerate(ordered):
        member_chunks = [chunks[i] for i in members]
        for i in members:
            labels[i] = ci
        terms = _top_terms(member_chunks)
        clusters.append({
            "id": f"cluster-{ci}",
            "label": make_label(terms),
            "summary": make_summary(member_chunks),
            "member_chunk_ids": [chunks[i]["id"] for i in members],
            "member_sources": sorted({chunks[i].get("source_path", "") for i in members}),
            "size": len(members),
        })

    # --- edges (one per pair, priority version_of > depends_on > supplements)
    edges = []
    for i in range(n):
        for j in range(i + 1, n):
            jac = _jaccard(text_sets[i], text_sets[j])
            relation = None
            score = 0.0
            if jac >= 0.85:
                relation, score = "version_of", jac
            else:
                ci, cj = chunks[i], chunks[j]
                imp_i, imp_j = _extract_imports_calls(ci), _extract_imports_calls(cj)
                if imp_i and imp_j and (imp_i & imp_j):
                    overlap = imp_i & imp_j
                    relation = "depends_on"
                    score = len(overlap) / max(1, min(len(imp_i), len(imp_j)))
                elif (ci.get("heading_path") or []) == (cj.get("heading_path") or []) \
                        and (ci.get("heading_path") or []) \
                        and ci.get("document_sha256") != cj.get("document_sha256"):
                    relation, score = "supplements", 1.0
            if relation:
                edges.append({
                    "source_chunk_id": chunks[i]["id"],
                    "target_chunk_id": chunks[j]["id"],
                    "relation": relation,
                    "score": round(float(score), 4),
                })
    edges.sort(key=lambda e: (e["source_chunk_id"], e["target_chunk_id"], e["relation"]))

    metrics = {
        "silhouette_score": round(_silhouette(cosine_mat, labels), 4),
        "coherence": round(_coherence(cosine_mat, labels), 4),
    }
    return {"clusters": clusters, "edges": edges, "metrics": metrics}


def label_clusters(clusters, chunks_by_id) -> list[dict]:
    """Attach top TF-IDF-term labels (and summaries) to cluster dicts."""
    out = []
    for cluster in clusters:
        members = [chunks_by_id[mid] for mid in cluster.get("member_chunk_ids", [])
                   if mid in chunks_by_id]
        labelled = dict(cluster)
        labelled["label"] = make_label(_top_terms(members))
        labelled["summary"] = make_summary(members)
        out.append(labelled)
    return out


__all__ = ["cluster_chunks", "label_clusters", "STOPWORDS"]
