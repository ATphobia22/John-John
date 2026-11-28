"""Tests for hybrid (RRF) search over the SQLite store."""

import hashlib

from database_layer.sqlite_store import SQLiteStore
from hybrid_search.search import hybrid_search, keyword_search, vector_search, make_citation
from semantic_engine.chunker import chunk_document
from semantic_engine.embeddings import LocalTfidfEmbedder

DOCS = [
    {
        "source_path": "plants.md",
        "sha256": hashlib.sha256(b"plants-doc").hexdigest(),
        "pages": [{"page_number": 3, "blocks": [
            {"kind": "heading", "text": "Photosynthesis"},
            {"kind": "prose",
             "text": "Photosynthesis uses chlorophyll in green leaves to capture "
                     "sunlight and turn carbon dioxide into oxygen and sugars."},
        ]}],
    },
    {
        "source_path": "quantum.md",
        "sha256": hashlib.sha256(b"quantum-doc").hexdigest(),
        "pages": [{"page_number": 1, "blocks": [
            {"kind": "heading", "text": "Quantum Computing"},
            {"kind": "prose",
             "text": "Quantum computers use qubits and superposition to factor "
                     "large numbers faster than classical machines."},
        ]}],
    },
    {
        "source_path": "bread.md",
        "sha256": hashlib.sha256(b"bread-doc").hexdigest(),
        "pages": [{"page_number": 7, "blocks": [
            {"kind": "heading", "text": "Sourdough"},
            {"kind": "prose",
             "text": "Baking sourdough bread needs flour water salt and a hot "
                     "oven with steam for a crisp crust."},
        ]}],
    },
]


def _ingest(store, embedder):
    for doc in DOCS:
        store.upsert_document({
            "sha256": doc["sha256"], "source_path": doc["source_path"],
            "title": doc["source_path"], "kind": "markdown",
            "size_bytes": 100, "metadata": {},
        })
        chunks = chunk_document(doc)
        for ch in chunks:
            store.upsert_block(ch)
            store.upsert_embedding(ch["id"], embedder.embed(ch["text"]))
    return store


def test_hybrid_search_returns_right_doc_first_with_exact_citation():
    store = SQLiteStore(":memory:")
    embedder = LocalTfidfEmbedder(dim=512)
    all_texts = []
    for doc in DOCS:
        all_texts += [c["text"] for c in chunk_document(doc)]
    embedder.fit(all_texts)
    _ingest(store, embedder)
    try:
        results = hybrid_search(store, "photosynthesis chlorophyll sunlight",
                                embedder, top_k=5)
        assert results
        top = results[0]
        assert top["block"]["source_path"] == "plants.md"
        # RRF scores sorted descending.
        scores = [r["score_rrf"] for r in results]
        assert scores == sorted(scores, reverse=True)
        # Exact citation: source path + page + lines + sha.
        plants_sha = DOCS[0]["sha256"]
        citation = top["citation"]
        assert "plants.md" in citation
        assert "p.3-3" in citation
        assert f"sha256:{plants_sha[:12]}" in citation
        assert citation == make_citation(top["block"])
        # Both rankings contributed for the top hit.
        assert top["rank_vector"] is not None
        assert top["rank_fts"] is not None
        # No duplicate blocks.
        assert len({r["block"]["id"] for r in results}) == len(results)
    finally:
        store.close()


def test_hybrid_search_filters_by_kind():
    store = SQLiteStore(":memory:")
    embedder = LocalTfidfEmbedder(dim=512)
    embedder.fit([c["text"] for d in DOCS for c in chunk_document(d)])
    _ingest(store, embedder)
    try:
        results = hybrid_search(store, "photosynthesis chlorophyll",
                                embedder, top_k=5, filters={"kind": "heading"})
        assert results
        assert all(r["block"]["kind"] == "heading" for r in results)
        results2 = hybrid_search(store, "photosynthesis chlorophyll",
                                 embedder, top_k=5,
                                 filters={"source_path": "quantum"})
        assert results2
        assert all("quantum" in r["block"]["source_path"] for r in results2)
    finally:
        store.close()


def test_keyword_and_vector_search_helpers():
    store = SQLiteStore(":memory:")
    embedder = LocalTfidfEmbedder(dim=512)
    embedder.fit([c["text"] for d in DOCS for c in chunk_document(d)])
    _ingest(store, embedder)
    try:
        kw = keyword_search(store, "sourdough bread", limit=5)
        assert kw and kw[0]["source_path"] == "bread.md"
        vec = vector_search(store, "qubits superposition factoring", embedder, top_k=5)
        assert vec and vec[0]["block"]["source_path"] == "quantum.md"
        assert vec[0]["score"] > vec[-1]["score"]
    finally:
        store.close()
