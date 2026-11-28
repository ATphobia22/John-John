-- ======================================================================
-- PostgreSQL + pgvector migration for the wrangle system
-- OPTIONAL: only used if a PostgreSQL instance is provisioned.
-- Mirrors the SQLite schema in database_layer/sqlite_store.py.
-- Requires: PostgreSQL 15+ with the pgvector and pg_trgm extensions.
-- No application code depends on this file; do not require psycopg.
-- ======================================================================

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ----------------------------------------------------------------------
-- documents: one row per ingested source document, keyed by SHA-256.
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    sha256            TEXT PRIMARY KEY,
    source_path       TEXT NOT NULL,
    title             TEXT,
    kind              TEXT,
    size_bytes        BIGINT,
    normalized_sha256 TEXT,
    minhash_json      JSONB,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    metadata_json     JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_documents_source_path ON documents (source_path);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON documents (created_at);

-- ----------------------------------------------------------------------
-- blocks: one row per chunk; id is the chunk id
-- (sha256 of "doc_sha:kind:start:end").
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS blocks (
    id                TEXT PRIMARY KEY,
    document_sha256   TEXT NOT NULL REFERENCES documents (sha256) ON DELETE CASCADE,
    source_path       TEXT NOT NULL,
    kind              TEXT NOT NULL,
    heading_path_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    text              TEXT NOT NULL,
    page_start        INTEGER,
    page_end          INTEGER,
    line_start        INTEGER,
    line_end          INTEGER,
    structural_json   JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_blocks_document ON blocks (document_sha256);
CREATE INDEX IF NOT EXISTS idx_blocks_kind ON blocks (kind);
CREATE INDEX IF NOT EXISTS idx_blocks_source_path ON blocks (source_path);
-- Full-text search over chunk text (PostgreSQL tsvector).
ALTER TABLE blocks ADD COLUMN IF NOT EXISTS text_tsv tsvector
    GENERATED ALWAYS AS (to_tsvector('english', coalesce(text, ''))) STORED;
CREATE INDEX IF NOT EXISTS idx_blocks_text_tsv ON blocks USING GIN (text_tsv);
-- Trigram index for substring / fuzzy matching on text and source path.
CREATE INDEX IF NOT EXISTS idx_blocks_text_trgm ON blocks USING GIN (text gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_blocks_path_trgm ON blocks USING GIN (source_path gin_trgm_ops);

-- ----------------------------------------------------------------------
-- embeddings: one 512-d vector per block (LocalTfidfEmbedder dim = 512).
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS embeddings (
    block_id    TEXT PRIMARY KEY REFERENCES blocks (id) ON DELETE CASCADE,
    vector      vector(512) NOT NULL,
    dim         INTEGER NOT NULL DEFAULT 512,
    CHECK (dim = 512)
);
-- HNSW index for approximate nearest-neighbour (cosine) search.
CREATE INDEX IF NOT EXISTS idx_embeddings_hnsw
    ON embeddings USING hnsw (vector vector_cosine_ops);

-- ----------------------------------------------------------------------
-- clusters: deterministic chunk clusters produced by clustering_taxonomy.
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clusters (
    id           TEXT PRIMARY KEY,
    label        TEXT,
    summary      TEXT,
    member_json  JSONB NOT NULL DEFAULT '[]'::jsonb,
    metrics_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

-- ----------------------------------------------------------------------
-- edges: relations between chunks (version_of / supplements / depends_on).
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS edges (
    id        SERIAL PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES blocks (id) ON DELETE CASCADE,
    target_id TEXT NOT NULL REFERENCES blocks (id) ON DELETE CASCADE,
    relation  TEXT NOT NULL CHECK (relation IN ('version_of', 'supplements', 'depends_on')),
    score     DOUBLE PRECISION NOT NULL DEFAULT 0,
    UNIQUE (source_id, target_id, relation)
);
CREATE INDEX IF NOT EXISTS idx_edges_source ON edges (source_id);
CREATE INDEX IF NOT EXISTS idx_edges_target ON edges (target_id);
CREATE INDEX IF NOT EXISTS idx_edges_relation ON edges (relation);

-- ----------------------------------------------------------------------
-- ingestion_runs: one row per ingestion run.
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id                SERIAL PRIMARY KEY,
    started_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at       TIMESTAMPTZ,
    files_seen        INTEGER NOT NULL DEFAULT 0,
    files_ingested    INTEGER NOT NULL DEFAULT 0,
    files_quarantined INTEGER NOT NULL DEFAULT 0,
    status            TEXT NOT NULL DEFAULT 'running'
);
CREATE INDEX IF NOT EXISTS idx_runs_status ON ingestion_runs (status);
