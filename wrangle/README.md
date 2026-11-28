# wrangle

Local-first wrangle system for the John-John collection: ingest files from
disk, store them in SQLite, embed text blocks with a **local TF-IDF**
embedder (not BGE, no network, no API keys), cluster them, and search
them with hybrid (FTS + vector) search. GitHub manifests (INDEX.md,
catalog.json, Mermaid graph) are generated from the local repo list, and
any GitHub write is dry-run by default.

## Design

- **Local-first.** Everything runs on this machine. The default store is
  SQLite (`./wrangle.db` or `$WRANGLE_DB`). Postgres (with pgvector) is
  optional — see `docker-compose.yml`.
- **Local embeddings.** TF-IDF vectors computed in-process
  (`semantic_engine.embeddings.LocalTfidfEmbedder`, dim 512). No model
  downloads, no external embedding service.
- **Honest errors.** If a module or the DB is missing, commands and API
  endpoints say so (exit 1 / HTTP 503) instead of returning fake data.
- **No credentials.** Nothing in this project reads, stores, or passes
  tokens. GitHub writes go through the `gh` CLI only, and only when
  explicitly enabled.

## Install

```bash
python -m venv .venv
.venv/bin/pip install -e .
```

Python 3.12+ is required. Pinned dependency versions are in
`pyproject.toml` (pytest 8.3.4, typer 0.12.5, fastapi 0.115.6,
pydantic 2.10.4, httpx 0.28.1, PyMuPDF 1.25.1, pdfplumber 0.11.5,
pypdf 5.2.0, rapidfuzz 3.10.1, ftfy 6.3.1, uvicorn 0.32.1).

## CLI

```bash
wrangle --help

# Ingest a directory into SQLite (hashes files, stores docs/blocks/embeddings)
wrangle ingest --root ~/workspace/john-john-collection --db ./wrangle.db --out ingest-summary.json

# Cluster stored blocks (threshold 0-1)
wrangle cluster --db ./wrangle.db --threshold 0.5

# Search, ranked citations as JSON (or --format markdown)
wrangle search --db ./wrangle.db --query "flood plain" --top-k 5
wrangle search --db ./wrangle.db --query "flood plain" --top-k 5 --format markdown

# GitHub manifests from the repo list (dry-run by default; writes INDEX.md + catalog.json)
wrangle github-sync --repos-file ../github-repos-list.txt --out-dir ./github-out
wrangle github-sync --repos-file ../github-repos-list.txt --execute   # still needs WRANGLE_ALLOW_GITHUB_WRITE=1
```

## API

```bash
export WRANGLE_DB=./wrangle.db
.venv/bin/uvicorn cli_api.api:app --host 127.0.0.1 --port 8000
```

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/health` | `{status, db, embedding}`; 503 if the DB file is missing |
| POST | `/search` | `{"query": "...", "top_k": 5, "filters": {}}` → ranked results with citations |
| GET | `/clusters` | Stored clusters; 503 if the DB file is missing |
| POST | `/ingest` | `{"root": "...", "db": "..."}` → ingestion summary |

```bash
curl localhost:8000/health
curl -X POST localhost:8000/search -H 'Content-Type: application/json' \
  -d '{"query": "flood plain", "top_k": 5}'
```

## Tests

```bash
.venv/bin/pytest            # all tests
.venv/bin/pytest tests/test_github_sync_mocked.py tests/test_api.py -v
```

GitHub tests mock `subprocess` — they never touch the network. API tests
use a temporary SQLite DB seeded through the real store/embedder when
those modules are available, and skip with a clear reason when they are
not yet built.

## Known issue: pinned typer 0.12.5 + click 8.5.1

The pinned pair is not fully compatible out of the box, and `cli_api/cli.py`
carries a small documented runtime shim (not a venv edit) for it:

- Typer passes `flag_value=None` for every option; Click 8.5 reads any
  non-`UNSET` flag value as "this is a flag", so value options took no
  value and `--dry-run/--execute` failed. The shim substitutes Click's
  `UNSET` sentinel.
- Typer's help renderer calls `make_metavar()` without the `ctx` argument
  Click 8.5 requires, so subcommand `--help` crashed. The shim delegates
  help records to Click's own renderer, and Rich markup mode is off
  (`rich_markup_mode=None`).
- Upgrading either Typer or Click past these pins should let the shim be
  deleted; until then, do not remove it.

## GitHub dry-run safety

- `GitHubSync` defaults to `dry_run=True`. `plan_branch`,
  `plan_commit`, and `create_pr_plan` only return plan dicts.
- `execute(plan)` raises `RuntimeError` unless **both** hold:
  `dry_run=False` **and** `WRANGLE_ALLOW_GITHUB_WRITE=1`.
- Execution uses the `gh` CLI via subprocess only. If `gh` is missing,
  execution fails with a clear error. No tokens anywhere.

## Postgres (optional)

SQLite is the default. To run the optional Postgres + pgvector service:

```bash
docker compose up -d db
```

The `app` service is a shell (`sleep infinity`) for interactive use;
SQLite remains the default store unless code is pointed at Postgres.

## What still needs the user

- **iCloud step:** the iCloud Drive files are not reachable from this VM;
  copy them locally first, then run `wrangle ingest --root <that copy>`.
- **Postgres (optional):** only if you want the pgvector store; override
  the dev-only password in `docker-compose.yml` before any shared use.
- **GitHub writes:** nothing is pushed or PR'd without you setting
  `WRANGLE_ALLOW_GITHUB_WRITE=1` and running with `--execute`.
- **No credentials:** never paste tokens or passwords into this project;
  `gh auth login` (your own terminal) is the only auth path.
