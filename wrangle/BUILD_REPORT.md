# Wrangle — Build Report

**Built:** 2026-11-28, America/Chicago
**Location:** `~/workspace/john-john-collection/wrangle/` (NOT pushed to GitHub — pushing is the parent agent's step)
**User permission:** full — "I give you permission for all of it. I allow all for this project."
**System:** Data & Knowledge Systems Engineering Squad build — all 9 phases, zero-stub / fail-closed.
**Size:** 316 KB excluding `.venv`; 36 Python files, ~5,400 lines of code + tests.

## Test result — verified by the coordinator, not just the builders

```
~/workspace/john-john-collection/wrangle/.venv/bin/pytest tests/ -q
71 passed, 8 warnings in ~4s
```

Breakdown: `test_pdf_and_wrangling.py` 32 passed · `test_semantic_clustering.py` 8 ·
`test_idempotent_upsert.py` 4 · `test_hybrid_search_rrf.py` 6 · `test_github_sync_mocked.py` 12 ·
`test_api.py` 9. The 8 warnings are pre-existing PyMuPDF/SWIG DeprecationWarnings only.

Independent end-to-end smoke test (coordinator, fresh temp dir, 3 files — flood note, grant note, Python file):
- `wrangle ingest` → 3 documents, 3 blocks, 3 embeddings, 0 skipped, 0 errors
- `wrangle cluster` → 3 clusters stored (3 unrelated docs correctly stayed separate; silhouette 0.0, coherence 0.0 for singletons)
- `wrangle search --query "Evansville river gauge flood"` → flood doc ranked first with exact citation
  `…/flood.md lines 1-4 sha256:ce7aed230ec6`
- `wrangle github-sync --dry-run` on the real repo list → 27 repos (19 public, 8 private), INDEX.md + catalog.json generated
- `wrangle --help` works; live uvicorn `/health` → `{"status":"ok","embedding":"tfidf-local"}`

One real bug found and fixed by the coordinator after the builders finished: citations rendered
`p.None-None` for Markdown/code chunks (no PDF page). Fixed in `hybrid_search/search.py`
(`make_citation`) and `cli_api/helpers.py` — page part is now omitted when there is no page.
Full suite re-run after the fix: **71 passed**.

## What was built (all 9 phases)

| Phase | What | Where |
|---|---|---|
| 1. Layout | `ingestion_parsers/`, `data_wrangling/`, `semantic_engine/`, `clustering_taxonomy/`, `database_layer/`, `hybrid_search/`, `github_expert/`, `cli_api/`, `tests/`, `deploy/` + pinned `pyproject.toml`, `README.md` runbook, `docker-compose.yml` | `wrangle/` |
| 2. Parsers | Recursive crawler (SHA-256 + deterministic 128-perm MinHash, exact + near-dup Jaccard ≥0.8, ZIP/TAR members, corrupt files quarantined not crashing); layout-aware PDF via PyMuPDF → pdfplumber tables → pypdf fallback, bboxes + heading levels + exact page provenance; Markdown heading-path sections; Python AST + generic code splitters; CSV/JSON normalizer (pandas if present, stdlib fallback) | `ingestion_parsers/` |
| 3. Wrangling | Encoding repair (ftfy + chardet), date/unit/currency canonicalization (unparseable → `None`, never invented), RapidFuzz entity resolution (≥85), JSONL quarantine log | `data_wrangling/` |
| 4. Chunking + semantic | Hierarchical chunker (heading/table boundaries never crossed, ~800 chars, sentence-boundary splits); **local TF-IDF embeddings only** — deterministic SHA-256 token→bucket hashing, dim 512, L2-normalized (see below) | `semantic_engine/` |
| 5. Grouping | Combined similarity 0.7·cosine + 0.3·structural Jaccard, deterministic greedy connected-components, edges `version_of` / `supplements` / `depends_on`, auto labels + summaries, real silhouette + coherence metrics | `clustering_taxonomy/` |
| 6. Database | SQLite + FTS5 default (zero-server): documents / blocks / embeddings / clusters / edges / ingestion_runs, idempotent SHA-256 upserts (re-run = no duplicate rows); optional PostgreSQL + pgvector migration SQL with HNSW + GIN indexes | `database_layer/` (+ `postgres_migration.sql`) |
| 7. Search | RRF (k=60) over dense cosine + FTS5 keyword, metadata filters, exact citations (path + page + lines + sha256 prefix) | `hybrid_search/` |
| 8. GitHub expert | Repo-list discovery from `inventories/github-repos-list.txt` (27 repos verified), INDEX.md + Mermaid + catalog.json generation, branch/commit/PR **planning**; execution is dry-run by default and refuses unless `WRANGLE_ALLOW_GITHUB_WRITE=1` and the `gh` CLI exists | `github_expert/` |
| 9. CLI + API + tests | Typer `wrangle ingest|cluster|search|github-sync`, FastAPI (`/health`, `/search`, `/clusters`, `/ingest`, honest 503 when DB missing), Pydantic v2 models, 71 pytest tests, `deploy/github-actions.yml` CI workflow | `cli_api/`, `tests/`, `deploy/` |

## Local TF-IDF vs optional — read this before expecting BGE

- **Embeddings are local TF-IDF, not BGE-M3 / Nomic.** `LocalTfidfEmbedder` (dim 512, SHA-256
  token hashing, smoothed IDF) is the default and the only embedding path that runs offline
  with zero downloads. It is labelled as such in code, in the README, and in `/health`
  (`"embedding":"tfidf-local"`). No fake BGE vectors anywhere.
- `optional_sentence_transformer_available()` returns `False` unless sentence-transformers is
  importable **and** a local model directory already exists. It never downloads a model.
- **PostgreSQL + pgvector is optional.** SQLite is the default; `docker-compose.yml` provisions
  `pgvector/pgvector:pg16` only if the operator chooses it. Docker was **not** verified on this
  VM (runc setns is not permitted here — same known VM limit as the i-CARE build); the compose
  file parses as valid YAML and the Postgres migration SQL is included.
- **OCR:** only if a `tesseract` binary exists on the machine. It does not on this VM, so
  scanned/image-only PDF pages are marked `ocr_needed=True` and quarantine-logged, never
  hallucinated.
- **`.7z` archives:** `py7zr` is not installed; 7z files are quarantine-logged, not silently skipped.
- **pandas:** not in the venv; the tabular normalizer uses its implemented stdlib path and
  switches to pandas automatically if it appears.

## Pinned dependencies (exact, installed in `.venv`)

pytest 8.3.4, typer 0.12.5, fastapi 0.115.6, pydantic 2.10.4, httpx 0.28.1, PyMuPDF 1.25.1,
pdfplumber 0.11.5, pypdf 5.2.0, rapidfuzz 3.10.1, ftfy 6.3.1, uvicorn 0.32.1, chardet 7.7.0
(plus click 8.5.1, starlette 0.41.3, anyio 4.16.0 transitively). See `pyproject.toml`.
Install: `python3 -m venv .venv && .venv/bin/pip install -e .` then `.venv/bin/pytest tests/ -q`.

## Known quirks (documented, not hidden)

- **Typer 0.12.5 + Click 8.5.1 incompatibility**, fixed by a small runtime shim in
  `cli_api/cli.py` (substitutes Click's `UNSET` sentinel for Typer's `flag_value=None`, and
  delegates help rendering to Click). Upgrading either library past these pins should let
  the shim be deleted. `wrangle --help` verified working.
- The `pass` statements in production code are all `except Exception: pass` guards on
  optional paths (encoding detection, optional `fit()`), not stub bodies. Verified by grep.
- No credentials, tokens, or API keys anywhere in the tree (grep-verified). The only password
  in the repo is the clearly-marked dev-only Postgres password in `docker-compose.yml`,
  with a comment to override it.
- No Anthony's Drive files (26.8 GB) or uploads (2.5 GB) were copied into this code tree.
  The system works from the inventories in `~/workspace/john-john-collection/`
  (`drive-inventory.md`, `github-repos-list.txt`, `local-user-files-list.txt`).

## What still needs the user (not blockers for this build)

1. **iCloud Drive** — still not inventoried (no connector / no Apple API). Copy iCloud Drive
   folders into Google Drive from the iPhone Files app, then re-run the Drive inventory and
   `wrangle ingest` on the result. See `~/workspace/john-john-collection/icloud-access-report.md`.
2. **GitHub push** — deliberately not done by this build (parent agent's step). The tree is
   ready to push; `.gitignore` excludes `.venv/`, `__pycache__/`, `*.db`, `wrangle.egg-info/`.
3. **Postgres (optional)** — only if the operator wants pgvector instead of SQLite; needs a
   machine where Docker actually runs.
4. **Tesseract / py7zr (optional)** — install on the operator machine if OCR or 7z support is wanted.

## File list (excluding `.venv`)

`pyproject.toml`, `README.md`, `BUILD_REPORT.md`, `.gitignore`, `docker-compose.yml`,
`ingestion_parsers/{__init__,crawler,pdf_parser,text_parser,code_parser,tabular}.py`,
`data_wrangling/{__init__,cleaning,entities,quarantine}.py`,
`semantic_engine/{__init__,chunker,embeddings}.py`,
`clustering_taxonomy/{__init__,clustering,labels}.py`,
`database_layer/{__init__,sqlite_store}.py`, `database_layer/postgres_migration.sql`,
`hybrid_search/{__init__,search}.py`, `github_expert/{__init__,discovery,manifests,sync}.py`,
`cli_api/{__init__,cli,api,models,helpers}.py`,
`tests/{conftest,test_pdf_and_wrangling,test_semantic_clustering,test_idempotent_upsert,test_hybrid_search_rrf,test_github_sync_mocked,test_api}.py`,
`deploy/github-actions.yml`.
