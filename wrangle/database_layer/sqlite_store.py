"""SQLite store with FTS5 full-text search.

Schema mirrors the PostgreSQL migration (see ``postgres_migration.sql``).
All upserts are idempotent on SHA-256 / block id (``INSERT OR REPLACE``
plus an explicit FTS5 re-sync), so re-running an ingestion produces no
duplicate rows.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    sha256 TEXT PRIMARY KEY,
    source_path TEXT,
    title TEXT,
    kind TEXT,
    size_bytes INTEGER,
    normalized_sha256 TEXT,
    minhash_json TEXT,
    created_at TEXT,
    metadata_json TEXT
);
CREATE TABLE IF NOT EXISTS blocks (
    id TEXT PRIMARY KEY,
    document_sha256 TEXT REFERENCES documents(sha256),
    source_path TEXT,
    kind TEXT,
    heading_path_json TEXT,
    text TEXT,
    page_start INTEGER,
    page_end INTEGER,
    line_start INTEGER,
    line_end INTEGER,
    structural_json TEXT
);
CREATE TABLE IF NOT EXISTS embeddings (
    block_id TEXT PRIMARY KEY REFERENCES blocks(id),
    vector_json TEXT,
    dim INTEGER
);
CREATE TABLE IF NOT EXISTS clusters (
    id TEXT PRIMARY KEY,
    label TEXT,
    summary TEXT,
    member_json TEXT,
    metrics_json TEXT
);
CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT,
    target_id TEXT,
    relation TEXT,
    score REAL,
    UNIQUE(source_id, target_id, relation)
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT,
    finished_at TEXT,
    files_seen INTEGER,
    files_ingested INTEGER,
    files_quarantined INTEGER,
    status TEXT
);
CREATE VIRTUAL TABLE IF NOT EXISTS blocks_fts USING fts5(
    block_id UNINDEXED, text, source_path, kind, tokenize='porter'
);
"""


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _fts_query(query: str) -> str:
    """Turn free text into a safe FTS5 query: quoted tokens joined by OR."""
    import re
    tokens = re.findall(r"[A-Za-z0-9_]+", query or "")
    if not tokens:
        return '""'
    return " OR ".join(f'"{t}"' for t in tokens)


class SQLiteStore:
    """SQLite (with FTS5) backing store for documents, blocks, embeddings,
    clusters, edges and ingestion runs."""

    def __init__(self, path: str | Path = ":memory:"):
        self.path = str(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # -- documents ------------------------------------------------------
    def upsert_document(self, doc: dict) -> bool:
        """Insert the document; return True if it is new, False if it
        already existed (content still replaced, idempotently)."""
        sha = doc.get("sha256") or doc.get("document_sha256")
        if not sha:
            raise ValueError("document dict needs a 'sha256'")
        existed = self.conn.execute(
            "SELECT 1 FROM documents WHERE sha256 = ?", (sha,)
        ).fetchone() is not None
        self.conn.execute(
            """INSERT OR REPLACE INTO documents
               (sha256, source_path, title, kind, size_bytes,
                normalized_sha256, minhash_json, created_at, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sha,
                doc.get("source_path"),
                doc.get("title"),
                doc.get("kind"),
                doc.get("size_bytes"),
                doc.get("normalized_sha256"),
                json.dumps(doc.get("minhash")) if doc.get("minhash") is not None else doc.get("minhash_json"),
                doc.get("created_at") or _now(),
                json.dumps(doc.get("metadata") or {}) if not isinstance(doc.get("metadata_json"), str) else doc.get("metadata_json"),
            ),
        )
        self.conn.commit()
        return not existed

    def get_document(self, sha256: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM documents WHERE sha256 = ?", (sha256,)
        ).fetchone()
        return dict(row) if row else None

    def all_documents(self) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM documents ORDER BY source_path, sha256")]

    def count_documents(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]

    # -- blocks ---------------------------------------------------------
    def upsert_block(self, chunk: dict) -> None:
        block_id = chunk.get("id")
        if not block_id:
            raise ValueError("chunk dict needs an 'id'")
        sig = chunk.get("structural_signature") or {}
        self.conn.execute(
            """INSERT OR REPLACE INTO blocks
               (id, document_sha256, source_path, kind, heading_path_json,
                text, page_start, page_end, line_start, line_end, structural_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                block_id,
                chunk.get("document_sha256"),
                chunk.get("source_path"),
                chunk.get("kind"),
                json.dumps(chunk.get("heading_path") or []),
                chunk.get("text", ""),
                chunk.get("page_start"),
                chunk.get("page_end"),
                chunk.get("line_start"),
                chunk.get("line_end"),
                json.dumps(sig),
            ),
        )
        # Keep the FTS5 table in sync (delete + insert = idempotent).
        self.conn.execute("DELETE FROM blocks_fts WHERE block_id = ?", (block_id,))
        self.conn.execute(
            "INSERT INTO blocks_fts (block_id, text, source_path, kind) VALUES (?, ?, ?, ?)",
            (block_id, chunk.get("text", ""), chunk.get("source_path"), chunk.get("kind")),
        )
        self.conn.commit()

    def get_block(self, block_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM blocks WHERE id = ?", (block_id,)).fetchone()
        return dict(row) if row else None

    def all_blocks(self) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM blocks ORDER BY source_path, id")]

    def count_blocks(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0]

    # -- embeddings -----------------------------------------------------
    def upsert_embedding(self, block_id: str, vector) -> None:
        vec = [float(v) for v in vector]
        self.conn.execute(
            "INSERT OR REPLACE INTO embeddings (block_id, vector_json, dim) VALUES (?, ?, ?)",
            (block_id, json.dumps(vec), len(vec)),
        )
        self.conn.commit()

    def get_embedding(self, block_id: str) -> list[float] | None:
        row = self.conn.execute(
            "SELECT vector_json FROM embeddings WHERE block_id = ?", (block_id,)
        ).fetchone()
        return json.loads(row[0]) if row else None

    def all_embeddings(self) -> dict[str, list[float]]:
        return {r[0]: json.loads(r[1]) for r in self.conn.execute(
            "SELECT block_id, vector_json FROM embeddings")}

    # -- clusters / edges ----------------------------------------------
    def upsert_cluster(self, cluster: dict) -> None:
        self.conn.execute(
            """INSERT OR REPLACE INTO clusters
               (id, label, summary, member_json, metrics_json)
               VALUES (?, ?, ?, ?, ?)""",
            (
                cluster.get("id"),
                cluster.get("label"),
                cluster.get("summary"),
                json.dumps(cluster.get("member_chunk_ids") or cluster.get("member_json") or []),
                json.dumps(cluster.get("metrics") or cluster.get("metrics_json") or {}),
            ),
        )
        self.conn.commit()

    def add_edge(self, source_id: str, target_id: str, relation: str, score: float = 0.0) -> None:
        self.conn.execute(
            """INSERT OR REPLACE INTO edges (source_id, target_id, relation, score)
               VALUES (?, ?, ?, ?)""",
            (source_id, target_id, relation, float(score)),
        )
        self.conn.commit()

    def all_edges(self) -> list[dict]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM edges ORDER BY id")]

    # -- ingestion runs -------------------------------------------------
    def start_run(self) -> int:
        cur = self.conn.execute(
            "INSERT INTO ingestion_runs (started_at, status) VALUES (?, 'running')",
            (_now(),),
        )
        self.conn.commit()
        return cur.lastrowid

    def finish_run(self, run_id: int, status: str = "completed",
                   files_seen: int = 0, files_ingested: int = 0,
                   files_quarantined: int = 0) -> None:
        self.conn.execute(
            """UPDATE ingestion_runs SET finished_at = ?, status = ?,
               files_seen = ?, files_ingested = ?, files_quarantined = ?
               WHERE id = ?""",
            (_now(), status, files_seen, files_ingested, files_quarantined, run_id),
        )
        self.conn.commit()

    # -- search ---------------------------------------------------------
    def search_fts(self, query: str, limit: int = 10) -> list[dict]:
        """FTS5 keyword search; each result is a block dict with ``rank``."""
        fts_q = _fts_query(query)
        rows = self.conn.execute(
            """SELECT b.*, f.rank AS rank FROM blocks_fts f
               JOIN blocks b ON b.id = f.block_id
               WHERE blocks_fts MATCH ?
               ORDER BY f.rank LIMIT ?""",
            (fts_q, limit),
        ).fetchall()
        # FTS5 bm25 rank is negative; more negative = better. ORDER BY rank
        # ascending already puts the best match first.
        return [dict(r) for r in rows]


__all__ = ["SQLiteStore"]
