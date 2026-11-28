"""Shared ingest / search / cluster helpers.

Written against the real sibling APIs:

- ``database_layer.sqlite_store.SQLiteStore`` — ``upsert_document(doc)``,
  ``upsert_block(chunk)``, ``upsert_embedding(block_id, vector)``,
  ``upsert_cluster(cluster)``, ``all_blocks()``, ``search_fts(query, limit)``.
- ``semantic_engine.embeddings.LocalTfidfEmbedder(dim=512)`` — ``fit`` /
  ``embed`` / ``embed_many``; ``semantic_engine.chunker.chunk_document``.
- ``ingestion_parsers.crawler.crawl(root)`` -> ``FileRecord``s.
- ``clustering_taxonomy.clustering.cluster_chunks(chunks, embedder, threshold=...)``
  -> ``{clusters, edges, metrics}``.
- ``hybrid_search.search.hybrid_search(store, query, embedder, top_k, filters)``
  -> ``[{block, score_rrf, citation, ...}]``.

If a sibling module is not importable, callers raise RuntimeError with
the real reason instead of faking success. Defensive ``_invoke`` fallbacks
cover signature drift in the store.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

TEXT_SUFFIXES = {
    ".txt", ".md", ".markdown", ".rst", ".py", ".json", ".csv", ".tsv",
    ".html", ".htm", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".js",
    ".ts", ".tsx", ".jsx", ".css", ".sh", ".sql",
}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".tox"}
MAX_FILE_BYTES = 5 * 1024 * 1024
BLOCK_CHARS = 1000


# ---------------------------------------------------------------- imports

def load_store(db_path: str | os.PathLike[str]):
    """Return a SQLiteStore for ``db_path`` or raise RuntimeError."""
    try:
        from database_layer.sqlite_store import SQLiteStore
    except ImportError as exc:
        raise RuntimeError(
            "database_layer.sqlite_store.SQLiteStore is not available "
            f"(import failed: {exc}). The database_layer module has not "
            "been built yet; ingestion/search cannot run without it."
        ) from exc
    return SQLiteStore(str(db_path))


def load_embedder():
    """Return a LocalTfidfEmbedder or raise RuntimeError."""
    try:
        from semantic_engine.embeddings import LocalTfidfEmbedder
    except ImportError as exc:
        raise RuntimeError(
            "semantic_engine.embeddings.LocalTfidfEmbedder is not available "
            f"(import failed: {exc}). The semantic_engine module has not "
            "been built yet; embeddings cannot be computed."
        ) from exc
    return LocalTfidfEmbedder(dim=512)


def embedder_available() -> bool:
    try:
        from semantic_engine.embeddings import LocalTfidfEmbedder  # noqa: F401
    except ImportError:
        return False
    return True


# ------------------------------------------------------- defensive calling

def _invoke(obj: Any, method: str, supplied: dict[str, Any]) -> Any:
    """Call ``obj.method`` with whatever subset of ``supplied`` it accepts.

    If the method takes a single positional parameter whose name is not
    among the supplied keys (e.g. ``upsert_document(doc)``), the whole
    ``supplied`` dict is passed as that one argument.
    """
    fn = getattr(obj, method)
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return fn(**supplied)
    params = [p for p in sig.parameters.values()
              if p.kind in (inspect.Parameter.POSITIONAL_ONLY,
                            inspect.Parameter.POSITIONAL_OR_KEYWORD)]
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
        return fn(**supplied)
    names = {p.name for p in params}
    if len(params) == 1 and params[0].name not in supplied:
        return fn(supplied)
    filtered = {k: v for k, v in supplied.items() if k in names}
    try:
        return fn(**filtered)
    except TypeError:
        ordered = [supplied[p.name] for p in params if p.name in supplied]
        return fn(*ordered)


def _as_dict(item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        return item
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if hasattr(item, "__dict__"):
        return dict(item.__dict__)
    return {"value": item}


def _text_of(item: Any) -> str:
    d = _as_dict(item)
    for key in ("text", "content", "body", "value"):
        if d.get(key):
            return str(d[key])
    return ""


def _id_of(item: Any, default: str = "") -> str:
    d = _as_dict(item)
    for key in ("block_id", "doc_id", "id", "path", "source"):
        if d.get(key):
            return str(d[key])
    return default


# ------------------------------------------------------------- file walking

def _walk_files(root: Path) -> list[Path]:
    """Simple os.walk file lister (fallback when the crawler is absent)."""
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            files.append(Path(dirpath) / name)
    return sorted(files)


def _crawl_records(root: Path) -> list[dict[str, Any]]:
    """Crawl with ingestion_parsers.crawler; fall back to os.walk records."""
    try:
        try:
            from ingestion_parsers.crawler import crawl as crawl_fn
        except ImportError:
            from ingestion_parsers.crawler import crawl_directory as crawl_fn  # type: ignore[no-redef]
        records = crawl_fn(str(root))
        out: list[dict[str, Any]] = []
        for rec in records or []:
            d = _as_dict(rec)
            if d.get("path"):
                out.append(d)
        if out:
            return out
    except Exception:
        pass
    out = []
    for path in _walk_files(root):
        try:
            data = path.read_bytes()
        except OSError:
            continue
        out.append({
            "path": str(path),
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "normalized_sha256": hashlib.sha256(data).hexdigest(),
            "minhash": [],
            "mime_kind": "application/octet-stream",
        })
    return out


def _extract_text(path: str) -> str:
    """Extract plain text from a file: PDF via the pdf parser, text via cleaning."""
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        try:
            from ingestion_parsers.pdf_parser import parse_pdf

            parsed = parse_pdf(path)
            if isinstance(parsed, dict):
                pages = parsed.get("pages") or []
                texts = [p.get("text", "") for p in pages if isinstance(p, dict)]
                if texts:
                    return "\n".join(texts)
                if parsed.get("text"):
                    return str(parsed["text"])
        except Exception:
            pass
        return ""
    if suffix not in TEXT_SUFFIXES:
        return ""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return ""
    if len(data) > MAX_FILE_BYTES:
        return ""
    try:
        from data_wrangling.cleaning import fix_text

        return fix_text(data)
    except Exception:
        return data.decode("utf-8", errors="ignore")


def _chunk_text(text: str, size: int = BLOCK_CHARS) -> list[str]:
    chunks: list[str] = []
    buf = ""
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        if len(buf) + len(para) + 2 <= size:
            buf = f"{buf}\n\n{para}" if buf else para
        else:
            if buf:
                chunks.append(buf)
            while len(para) > size:
                chunks.append(para[:size])
                para = para[size:]
            buf = para
    if buf:
        chunks.append(buf)
    return chunks or ([text[:size]] if text.strip() else [])


def _chunk_document(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Chunk via semantic_engine.chunker; fall back to plain 1000-char chunks."""
    try:
        from semantic_engine.chunker import chunk_document

        chunks = chunk_document(doc)
        if chunks:
            return chunks
    except Exception:
        pass
    sha = doc.get("sha256") or ""
    out = []
    for i, piece in enumerate(_chunk_text(doc.get("text", ""))):
        out.append({
            "id": f"{sha}#{i}",
            "document_sha256": sha,
            "source_path": doc.get("source_path", ""),
            "kind": "text",
            "heading_path": [],
            "text": piece,
            "page_start": None,
            "page_end": None,
            "line_start": None,
            "line_end": None,
            "structural_signature": {},
        })
    return out


# ------------------------------------------------------------------ ingest

def ingest_directory(root: str | os.PathLike[str], db_path: str | os.PathLike[str]) -> dict[str, Any]:
    """Walk ``root``, hash files, and store docs/blocks/embeddings in SQLite.

    Returns a summary dict (see IngestSummary). Raises RuntimeError if
    the store is unavailable or ``root`` does not exist.
    """
    root_path = Path(root)
    if not root_path.is_dir():
        raise RuntimeError(f"Ingest root does not exist or is not a directory: {root}")
    store = load_store(db_path)
    records = _crawl_records(root_path)
    run_id = None
    try:
        run_id = store.start_run()
    except Exception:
        run_id = None
    documents = blocks = embeddings = skipped = 0
    errors: list[str] = []
    pending: list[dict[str, Any]] = []

    for rec in records:
        path = rec["path"]
        sha = rec.get("sha256") or hashlib.sha256(Path(path).read_bytes()).hexdigest()
        text = _extract_text(path)
        if not text.strip():
            skipped += 1
            continue
        doc = {
            "sha256": sha,
            "source_path": path,
            "title": Path(path).name,
            "kind": rec.get("mime_kind") or "text",
            "size_bytes": rec.get("size_bytes"),
            "normalized_sha256": rec.get("normalized_sha256"),
            "minhash": rec.get("minhash"),
        }
        try:
            store.upsert_document(doc)
            documents += 1
        except Exception as exc:  # noqa: BLE001 - report, keep going
            try:
                _invoke(store, "upsert_document", doc)
                documents += 1
            except Exception as exc2:  # noqa: BLE001
                errors.append(f"{path}: upsert_document failed: {exc2 or exc}")
                continue
        chunks = _chunk_document({**doc, "text": text})
        for chunk in chunks:
            try:
                store.upsert_block(chunk)
                blocks += 1
                pending.append(chunk)
            except Exception as exc:  # noqa: BLE001
                try:
                    _invoke(store, "upsert_block", chunk)
                    blocks += 1
                    pending.append(chunk)
                except Exception as exc2:  # noqa: BLE001
                    errors.append(f"{chunk.get('id')}: upsert_block failed: {exc2 or exc}")

    if pending:
        try:
            embedder = load_embedder()
            texts = [c.get("text", "") for c in pending]
            if hasattr(embedder, "fit"):
                embedder.fit(texts)
            vectors = (
                embedder.embed_many(texts)
                if hasattr(embedder, "embed_many")
                else [embedder.embed(t) for t in texts]
            )
            for chunk, vector in zip(pending, vectors):
                try:
                    store.upsert_embedding(chunk["id"], list(vector))
                    embeddings += 1
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{chunk.get('id')}: upsert_embedding failed: {exc}")
        except RuntimeError:
            errors.append("Embedder unavailable: blocks stored without embeddings.")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Embedding failed: {exc}")

    if run_id is not None:
        try:
            store.finish_run(run_id, files_seen=len(records),
                             files_ingested=documents, files_quarantined=skipped)
        except Exception:
            pass
    try:
        store.close()
    except Exception:
        pass
    return {
        "files_seen": len(records),
        "documents": documents,
        "blocks": blocks,
        "embeddings": embeddings,
        "skipped": skipped,
        "errors": errors,
    }


# ------------------------------------------------------------------ search

def _normalise_result(item: Any, query: str) -> dict[str, Any]:
    d = _as_dict(item)
    block = d.get("block") if isinstance(d.get("block"), dict) else d
    text = str(block.get("text") or d.get("text") or "")
    doc_id = block.get("document_sha256") or block.get("doc_id") or d.get("doc_id")
    path = block.get("source_path") or block.get("path") or d.get("path") or d.get("source")
    score = d.get("score_rrf", d.get("score", d.get("similarity", d.get("rank", 0.0))))
    try:
        score = float(score)
    except (TypeError, ValueError):
        score = 0.0
    if "rank" in d and "score_rrf" not in d and "score" not in d:
        score = -score  # FTS5 bm25 rank is negative; more negative = better
    citation = d.get("citation") or ""
    if not citation:
        sha = str(block.get("document_sha256") or doc_id or "")
        page_start = block.get("page_start")
        page_end = block.get("page_end")
        page_part = f"p.{page_start}-{page_end} " if page_start is not None else ""
        citation = (
            f"{path or doc_id or 'unknown'} "
            f"{page_part}"
            f"lines {block.get('line_start')}-{block.get('line_end')} "
            f"sha256:{sha[:12]}"
        )
    return {
        "score": score,
        "doc_id": str(doc_id) if doc_id else None,
        "path": str(path) if path else None,
        "source": str(block.get("source_path") or path or doc_id or ""),
        "text": text,
        "citation": citation,
    }


def _keyword_fallback(store: Any, query: str, top_k: int) -> list[dict[str, Any]]:
    terms = {t.lower() for t in query.split() if len(t) > 2}
    try:
        blocks = store.all_blocks() or []
    except Exception:
        return []
    scored: list[tuple[float, Any]] = []
    for item in blocks:
        text = _text_of(item).lower()
        if not text:
            continue
        hits = sum(1 for t in terms if t in text)
        if hits:
            scored.append((hits / max(len(terms), 1), item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [_normalise_result(item, query) for _score, item in scored[:top_k]]


def run_search(
    db_path: str | os.PathLike[str],
    query: str,
    top_k: int = 5,
    filters: dict | None = None,
) -> list[dict[str, Any]]:
    """Ranked search with citations. Raises RuntimeError if no backend works."""
    store = load_store(db_path)
    try:
        # 1. Hybrid search (preferred) — needs a fitted embedder.
        try:
            from hybrid_search.search import hybrid_search
        except ImportError:
            hybrid_search = None  # type: ignore[assignment]
        last_error = ""
        if hybrid_search is not None:
            try:
                embedder = load_embedder()
                try:
                    texts = [_text_of(b) for b in store.all_blocks() if _text_of(b)]
                    if texts and hasattr(embedder, "fit"):
                        embedder.fit(texts)
                except Exception:
                    pass
                results = hybrid_search(store, query, embedder, top_k, filters or {})
                if results:
                    return [_normalise_result(r, query) for r in results]
            except RuntimeError:
                raise
            except Exception as exc:  # noqa: BLE001 - fall through to FTS
                last_error = str(exc)
        else:
            last_error = "hybrid_search.search.hybrid_search is not available"
        # 2. Full-text search on the store.
        try:
            results = store.search_fts(query, limit=top_k)
            if results:
                return [_normalise_result(r, query) for r in list(results)[:top_k]]
        except Exception:
            pass
        # 3. Keyword overlap over stored blocks/documents.
        fallback = _keyword_fallback(store, query, top_k)
        if fallback:
            return fallback
        raise RuntimeError(
            "Search found no results and no search backend is usable: "
            f"hybrid search unavailable ({last_error}); FTS and keyword "
            "fallback returned nothing. The store may be empty or the "
            "hybrid_search module has not been built yet."
        )
    finally:
        try:
            store.close()
        except Exception:
            pass


# ----------------------------------------------------------------- cluster

def _normalise_clusters(raw: Any) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if isinstance(raw, dict):
        raw = raw.get("clusters", [])
    items = raw if isinstance(raw, list) else [raw]
    clusters: list[dict[str, Any]] = []
    for i, item in enumerate(items):
        if isinstance(item, (list, tuple)):
            members = [str(m) for m in item]
            clusters.append({"id": f"cluster-{i}", "label": None, "members": members, "size": len(members)})
            continue
        d = _as_dict(item)
        members = (
            d.get("members") or d.get("member_chunk_ids")
            or d.get("member_json") or d.get("repos") or d.get("documents") or []
        )
        if isinstance(members, str):
            try:
                members = json.loads(members)
            except json.JSONDecodeError:
                members = [members]
        member_ids = [str(m) for m in (members or [])]
        label = d.get("label") or d.get("name") or d.get("topic")
        clusters.append({
            "id": str(d.get("id") or d.get("cluster_id") or f"cluster-{i}"),
            "label": str(label) if label else None,
            "members": member_ids,
            "size": int(d.get("size") or len(member_ids)),
            "summary": d.get("summary"),
        })
    return clusters


def _persist_clusters(db_path: str | os.PathLike[str], store: Any, clusters: list[dict[str, Any]]) -> None:
    """Store clusters via the store's upsert_cluster (member_chunk_ids)."""
    for cluster in clusters:
        payload = {
            "id": cluster["id"],
            "label": cluster["label"],
            "summary": cluster.get("summary"),
            "member_chunk_ids": cluster["members"],
            "metrics": {},
        }
        try:
            store.upsert_cluster(payload)
        except Exception:
            _invoke(store, "upsert_cluster", payload)


def read_clusters(db_path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    """Read stored clusters from the SQLite clusters table."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        try:
            rows = conn.execute(
                "SELECT id, label, summary, member_json, metrics_json FROM clusters"
            ).fetchall()
            member_col = 3
        except sqlite3.Error:
            rows = conn.execute(
                "SELECT id, label, members_json, size FROM clusters"
            ).fetchall()
            member_col = 2
    except sqlite3.Error:
        return []
    finally:
        conn.close()
    out = []
    for row in rows:
        try:
            members = json.loads(row[member_col] or "[]")
        except (json.JSONDecodeError, TypeError):
            members = []
        out.append({
            "id": row[0],
            "label": row[1],
            "members": [str(m) for m in members],
            "size": len(members),
            "summary": row[2] if member_col == 3 else None,
        })
    return out


def run_clustering(db_path: str | os.PathLike[str], threshold: float = 0.5) -> dict[str, Any]:
    """Cluster stored blocks and persist the clusters. Returns a summary."""
    store = load_store(db_path)
    try:
        try:
            from clustering_taxonomy.clustering import cluster_chunks
        except ImportError as exc:
            raise RuntimeError(
                "clustering_taxonomy.clustering.cluster_chunks is not available "
                f"(import failed: {exc}). The clustering_taxonomy module has "
                "not been built yet; clustering cannot run."
            ) from exc
        try:
            blocks = store.all_blocks() or []
        except Exception as exc:
            raise RuntimeError(f"Could not read blocks from the store: {exc}") from exc
        if not blocks:
            return {"clusters": 0, "blocks": 0, "threshold": threshold, "stored": [], "metrics": {}}
        embedder = load_embedder()
        try:
            raw = cluster_chunks(blocks, embedder, threshold=threshold)
        except TypeError:
            raw = cluster_chunks(blocks, embedder)
        result = raw if isinstance(raw, dict) else {"clusters": raw, "edges": [], "metrics": {}}
        clusters = _normalise_clusters(result.get("clusters"))
        _persist_clusters(db_path, store, clusters)
        for edge in result.get("edges") or []:
            try:
                store.add_edge(
                    edge.get("source_chunk_id"), edge.get("target_chunk_id"),
                    edge.get("relation"), float(edge.get("score") or 0.0),
                )
            except Exception:
                pass
        return {
            "clusters": len(clusters),
            "blocks": len(blocks),
            "threshold": threshold,
            "stored": [c["id"] for c in clusters],
            "metrics": result.get("metrics") or {},
        }
    finally:
        try:
            store.close()
        except Exception:
            pass
