"""Shared Pydantic v2 models for the CLI and the FastAPI app."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query text.")
    top_k: int = Field(5, ge=1, le=50, description="Maximum results to return.")
    filters: dict | None = Field(default=None, description="Optional metadata filters.")


class SearchResult(BaseModel):
    score: float = 0.0
    doc_id: str | None = None
    path: str | None = None
    source: str | None = None
    text: str = ""
    citation: str = ""


class ClusterOut(BaseModel):
    id: str
    label: str | None = None
    members: list[str] = Field(default_factory=list)
    size: int | None = None


class IngestRequest(BaseModel):
    root: str = Field(..., min_length=1, description="Directory to ingest.")
    db: str | None = Field(default=None, description="SQLite DB path (default: WRANGLE_DB or ./wrangle.db).")


class IngestSummary(BaseModel):
    files_seen: int = 0
    documents: int = 0
    blocks: int = 0
    embeddings: int = 0
    skipped: int = 0
    errors: list[str] = Field(default_factory=list)


class HealthOut(BaseModel):
    status: str
    db: str
    embedding: str
