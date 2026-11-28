"""database_layer: SQLite (FTS5) store + optional PostgreSQL migration."""

from .sqlite_store import SQLiteStore

__all__ = ["SQLiteStore"]
