"""Tests for idempotent upserts and FTS5 search in the SQLite store."""

from database_layer.sqlite_store import SQLiteStore


def _doc(sha="sha-doc-1", path="doc1.md"):
    return {
        "sha256": sha,
        "source_path": path,
        "title": "Doc One",
        "kind": "markdown",
        "size_bytes": 123,
        "normalized_sha256": "norm-" + sha,
        "minhash": [1, 2, 3],
        "metadata": {"author": "tester"},
    }


def _block(block_id="block-1", sha="sha-doc-1", text="The quick brown fox jumps."):
    return {
        "id": block_id,
        "document_sha256": sha,
        "source_path": "doc1.md",
        "kind": "prose",
        "heading_path": ["Animals"],
        "text": text,
        "page_start": 1,
        "page_end": 1,
        "line_start": 1,
        "line_end": 2,
        "structural_signature": {"heading_tokens": ["animals"], "table_columns": [],
                                 "code_symbols": [], "token_count": 5},
    }


def test_upsert_same_document_twice_is_one_row():
    store = SQLiteStore(":memory:")
    try:
        assert store.upsert_document(_doc()) is True   # new
        assert store.upsert_document(_doc()) is False  # already existed
        assert store.count_documents() == 1
        assert store.get_document("sha-doc-1")["source_path"] == "doc1.md"
        assert len(store.all_documents()) == 1
    finally:
        store.close()


def test_upsert_same_block_twice_is_one_row():
    store = SQLiteStore(":memory:")
    try:
        store.upsert_document(_doc())
        store.upsert_block(_block())
        store.upsert_block(_block())
        store.upsert_block(_block(text="The quick brown fox jumps."))  # same id, same text
        assert store.count_blocks() == 1
        assert store.get_block("block-1")["text"] == "The quick brown fox jumps."
        # Re-upsert with changed text replaces in place, still one row.
        store.upsert_block(_block(text="A completely different sentence here."))
        assert store.count_blocks() == 1
        assert store.get_block("block-1")["text"] == "A completely different sentence here."
        # FTS reflects the replacement, not the stale text.
        assert store.search_fts("completely different") != []
        assert store.search_fts("quick brown fox") == []
    finally:
        store.close()


def test_fts_finds_inserted_text():
    store = SQLiteStore(":memory:")
    try:
        store.upsert_document(_doc())
        store.upsert_block(_block())
        store.upsert_block(_block("block-2", text="Quantum entanglement links distant particles."))
        hits = store.search_fts("quick brown fox")
        assert len(hits) == 1
        assert hits[0]["id"] == "block-1"
        assert "rank" in hits[0]
        hits2 = store.search_fts("entanglement")
        assert [h["id"] for h in hits2] == ["block-2"]
        assert store.search_fts("nonexistentwordxyz") == []
    finally:
        store.close()


def test_embeddings_and_clusters_and_runs_roundtrip():
    store = SQLiteStore(":memory:")
    try:
        store.upsert_document(_doc())
        store.upsert_block(_block())
        store.upsert_embedding("block-1", [0.5, 0.5, 0.5, 0.5])
        store.upsert_embedding("block-1", [0.5, 0.5, 0.5, 0.5])  # idempotent
        assert store.get_embedding("block-1") == [0.5, 0.5, 0.5, 0.5]
        store.upsert_cluster({"id": "cluster-0", "label": "fox",
                              "summary": "The quick brown fox jumps. (1 chunk)",
                              "member_chunk_ids": ["block-1"], "metrics": {}})
        store.upsert_cluster({"id": "cluster-0", "label": "fox",
                              "summary": "The quick brown fox jumps. (1 chunk)",
                              "member_chunk_ids": ["block-1"], "metrics": {}})
        store.add_edge("block-1", "block-1", "version_of", 1.0)
        store.add_edge("block-1", "block-1", "version_of", 1.0)  # idempotent
        assert len(store.all_edges()) == 1
        run_id = store.start_run()
        store.finish_run(run_id, status="completed", files_seen=3,
                         files_ingested=2, files_quarantined=1)
        row = store.conn.execute(
            "SELECT * FROM ingestion_runs WHERE id = ?", (run_id,)).fetchone()
        assert row["status"] == "completed" and row["files_ingested"] == 2
    finally:
        store.close()
