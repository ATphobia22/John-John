"""FastAPI app for the wrangle system.

Store path comes from env ``WRANGLE_DB`` (default ``./wrangle.db``).
Endpoints return an honest HTTP 503 when the DB file is missing instead
of fake data.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

from cli_api.helpers import (
    embedder_available,
    ingest_directory,
    read_clusters,
    run_search,
)
from cli_api.models import (
    ClusterOut,
    HealthOut,
    IngestRequest,
    IngestSummary,
    SearchRequest,
    SearchResult,
)

app = FastAPI(title="wrangle", version="0.1.0")


def _db_path(explicit: str | None = None) -> Path:
    return Path(explicit or os.environ.get("WRANGLE_DB") or "./wrangle.db")


def _require_db(path: Path) -> Path:
    if not path.is_file():
        raise HTTPException(
            status_code=503,
            detail=f"Database file not found: {path}. Ingest data first "
            "(wrangle ingest --root <dir> --db <path>) — no fake data is served.",
        )
    return path


@app.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    path = _db_path()
    _require_db(path)
    return HealthOut(
        status="ok",
        db=str(path),
        embedding="tfidf-local" if embedder_available() else "unavailable",
    )


@app.post("/search")
def search(body: SearchRequest) -> dict:
    path = _require_db(_db_path())
    try:
        results = run_search(str(path), body.query, body.top_k, body.filters)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "query": body.query,
        "results": [SearchResult(**r).model_dump() for r in results],
    }


@app.get("/clusters", response_model=list[ClusterOut])
def clusters() -> list[ClusterOut]:
    path = _require_db(_db_path())
    return [ClusterOut(**c) for c in read_clusters(str(path))]


@app.post("/ingest", response_model=IngestSummary)
def ingest(body: IngestRequest) -> IngestSummary:
    root = Path(body.root)
    if not root.is_dir():
        raise HTTPException(status_code=400, detail=f"Ingest root is not a directory: {body.root}")
    db_path = _db_path(body.db)
    try:
        summary = ingest_directory(str(root), str(db_path))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return IngestSummary(**summary)
