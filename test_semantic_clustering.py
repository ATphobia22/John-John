"""Tests for the semantic chunker, TF-IDF embedder and clustering."""

import hashlib
import math

from clustering_taxonomy.clustering import cluster_chunks
from clustering_taxonomy.labels import make_label, make_summary
from semantic_engine.chunker import chunk_document
from semantic_engine.embeddings import LocalTfidfEmbedder, optional_sentence_transformer_available


def _mk_chunk(text, heading_path=None, doc_sha="docsha", source="a.md", kind="prose"):
    cid = hashlib.sha256(f"{doc_sha}:{kind}:{text[:10]}".encode()).hexdigest()
    return {
        "id": cid,
        "document_sha256": doc_sha,
        "source_path": source,
        "kind": kind,
        "heading_path": list(heading_path or []),
        "text": text,
        "page_start": 1,
        "page_end": 1,
        "line_start": 1,
        "line_end": 1,
        "structural_signature": {
            "heading_tokens": [t.lower() for h in (heading_path or []) for t in h.split()],
            "table_columns": [],
            "code_symbols": [],
            "token_count": len(text.split()),
        },
    }


# --- chunker ------------------------------------------------------------

def test_chunker_respects_heading_boundaries():
    doc = {
        "source_path": "doc.md",
        "sha256": "abc123",
        "sections": [
            {"heading": "Cats", "text": "Cats are small furry animals. They sleep all day."},
            {"heading": "Dogs", "text": "Dogs are loyal animals. They bark at strangers."},
        ],
    }
    chunks = chunk_document(doc)
    assert chunks
    prose = [c for c in chunks if c["kind"] == "prose"]
    assert len(prose) == 2
    assert prose[0]["heading_path"] == ["Cats"]
    assert prose[1]["heading_path"] == ["Dogs"]
    assert "Dogs" not in prose[0]["text"] and "Cats" not in prose[1]["text"]
    for c in chunks:
        assert len(c["id"]) == 64
        assert c["document_sha256"] == "abc123"
        assert c["source_path"] == "doc.md"


def test_chunker_never_splits_table_row():
    rows = [f"| item{i:02d} | value{i:02d} | note{i:02d} |" for i in range(40)]
    table_text = "\n".join(rows)
    assert len(table_text) > 800
    doc = {
        "source_path": "t.md",
        "sha256": "tab1",
        "pages": [{"page_number": 2, "blocks": [
            {"kind": "table", "text": table_text, "columns": ["item", "value", "note"]},
        ]}],
    }
    chunks = chunk_document(doc)
    assert len(chunks) >= 2  # long table must split, but only between rows
    for c in chunks:
        assert c["kind"] == "table"
        assert c["page_start"] == 2 and c["page_end"] == 2
        for line in c["text"].splitlines():
            assert line in rows, f"partial row in chunk: {line!r}"
        assert c["structural_signature"]["table_columns"] == ["item", "value", "note"]
    # Every original row appears in exactly one chunk.
    seen = [ln for c in chunks for ln in c["text"].splitlines()]
    assert sorted(seen) == sorted(rows)


def test_chunker_prose_max_length_and_sentence_boundaries():
    sentence = "The quick brown fox jumps over the lazy dog. "
    text = sentence * 60  # ~2700 chars, no paragraph breaks
    doc = {"source_path": "p.md", "sha256": "p1", "text": text}
    chunks = chunk_document(doc)
    assert len(chunks) >= 3
    for c in chunks:
        assert len(c["text"]) <= 850  # ~800 max + small tolerance
        stripped = c["text"].strip()
        # Split only at a sentence boundary: chunk ends with sentence punctuation.
        assert stripped[-1] in ".!?"


def test_chunker_pages_heading_blocks():
    doc = {
        "source_path": "d.md",
        "sha256": "d1",
        "pages": [{"page_number": 1, "blocks": [
            {"kind": "heading", "text": "Introduction"},
            {"kind": "prose", "text": "Hello world. This is prose."},
            {"kind": "heading", "text": "Methods"},
            {"kind": "prose", "text": "We measured things carefully."},
        ]}],
    }
    chunks = chunk_document(doc)
    prose = [c for c in chunks if c["kind"] == "prose"]
    assert [c["heading_path"] for c in prose] == [["Introduction"], ["Methods"]]


# --- embedder -----------------------------------------------------------

def test_tfidf_embedder_deterministic_normalized():
    emb = LocalTfidfEmbedder(dim=512)
    emb.fit(["The cat sits on the mat.", "Dogs bark loudly at night."])
    v1 = emb.embed("The cat sits on the mat.")
    v2 = emb.embed("The cat sits on the mat.")
    assert len(v1) == 512
    assert v1 == v2  # deterministic: same text, same vector
    norm = math.sqrt(sum(x * x for x in v1))
    assert abs(norm - 1.0) < 1e-9
    assert emb.embed("Dogs bark loudly at night.") != v1


def test_tfidf_embedder_empty_text_zero_vector():
    emb = LocalTfidfEmbedder(dim=512)
    emb.fit(["some corpus text here"])
    assert emb.embed("") == [0.0] * 512
    assert emb.embed("   ") == [0.0] * 512
    many = emb.embed_many(["hello world", ""])
    assert len(many) == 2 and many[1] == [0.0] * 512


def test_optional_sentence_transformer_never_downloads():
    # No sentence-transformers installed in this venv; must be False.
    assert optional_sentence_transformer_available() is False


# --- clustering ---------------------------------------------------------

def test_clustering_groups_near_identical_and_separates_unrelated():
    emb = LocalTfidfEmbedder(dim=512)
    chunks = [
        _mk_chunk("Photosynthesis uses chlorophyll in green leaves to capture sunlight.",
                  ["Plants"], "doc1", "plants.md"),
        _mk_chunk("Photosynthesis uses chlorophyll in green leaves to capture sunlight energy.",
                  ["Plants"], "doc1", "plants.md"),
        _mk_chunk("Photosynthesis uses chlorophyll in green leaves to capture sunlight.",
                  ["Plants"], "doc2", "plants2.md"),
        _mk_chunk("Quantum computers use qubits and superposition for fast factoring.",
                  ["Computing"], "doc3", "quantum.md"),
        _mk_chunk("Baking sourdough bread needs flour water salt and a hot oven.",
                  ["Cooking"], "doc4", "bread.md"),
    ]
    result = cluster_chunks(chunks, emb, threshold=0.55)
    assert -1.0 <= result["metrics"]["silhouette_score"] <= 1.0
    assert 0.0 <= result["metrics"]["coherence"] <= 1.0
    by_id = {c["id"]: c for c in chunks}
    cluster_of = {}
    for cl in result["clusters"]:
        for mid in cl["member_chunk_ids"]:
            cluster_of[mid] = cl["id"]
    # The three near-identical photosynthesis chunks share one cluster.
    photo_ids = [chunks[i]["id"] for i in range(3)]
    assert len({cluster_of[i] for i in photo_ids}) == 1
    # Unrelated chunks are not in the photosynthesis cluster.
    assert cluster_of[chunks[3]["id"]] != cluster_of[photo_ids[0]]
    assert cluster_of[chunks[4]["id"]] != cluster_of[photo_ids[0]]
    # Labels / summaries are populated.
    for cl in result["clusters"]:
        assert cl["label"]
        assert cl["summary"]
        assert cl["size"] == len(cl["member_chunk_ids"])
        assert cl["member_sources"]


def test_clustering_edges_version_of_and_supplements():
    emb = LocalTfidfEmbedder(dim=512)
    text = "Photosynthesis uses chlorophyll in green leaves to capture sunlight."
    chunks = [
        _mk_chunk(text, ["Plants"], "doc1", "plants.md"),
        _mk_chunk(text, ["Plants"], "doc2", "plants2.md"),  # near-dup, other doc
        _mk_chunk("Chlorophyll absorbs blue and red light in leaves.",
                  ["Plants"], "doc3", "plants3.md"),  # same heading, other doc
    ]
    result = cluster_chunks(chunks, emb, threshold=0.55)
    relations = {(e["source_chunk_id"], e["target_chunk_id"]): e["relation"]
                 for e in result["edges"]}
    assert relations[(chunks[0]["id"], chunks[1]["id"])] == "version_of"
    assert relations[(chunks[0]["id"], chunks[2]["id"])] == "supplements"


def test_labels_helpers():
    assert make_label(["alpha", "beta"]) == "alpha / beta"
    assert make_label([]) == "untitled"
    summary = make_summary([_mk_chunk("First sentence here. Second one follows.",
                                       ["H"], "d", "s.md")])
    assert summary.startswith("First sentence here.")
    assert "(1 chunk)" in summary
    assert make_summary([]).startswith("Empty cluster")


def test_clustering_empty_input():
    result = cluster_chunks([], LocalTfidfEmbedder())
    assert result["clusters"] == [] and result["edges"] == []
    assert result["metrics"]["silhouette_score"] == 0.0
