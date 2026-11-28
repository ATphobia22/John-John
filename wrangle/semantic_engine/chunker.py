"""Hierarchical, structure-aware chunker.

Splits a parsed document into chunks that respect document structure:
heading boundaries are never crossed, table rows are never split, and
prose is split only at sentence / paragraph boundaries.

Input: a generic parsed-document dict (as produced by ingestion_parsers)
with keys ``source_path`` / ``sha256`` and one of ``pages``, ``sections``,
``symbols`` or plain ``text``.

Output: a list of chunk dicts, each with ``id``, ``document_sha256``,
``source_path``, ``kind``, ``heading_path``, ``text``, ``page_start``,
``page_end``, ``line_start``, ``line_end`` and ``structural_signature``.
"""

from __future__ import annotations

import hashlib
import re

MAX_PROSE_CHARS = 800
OVERLAP_CHARS = 100

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[A-Za-z0-9_]+")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _WORD.findall(text or "")]


def _heading_tokens(heading_path: list[str]) -> list[str]:
    seen: list[str] = []
    for h in heading_path or []:
        for tok in _tokens(h):
            if tok not in seen:
                seen.append(tok)
    return seen


def _first_sentence(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    m = re.search(r"[.!?](\s|$)", text)
    if m:
        return text[: m.start() + 1].strip()
    return text.split("\n", 1)[0].strip()


def _split_prose(text: str) -> list[str]:
    """Split prose into <= ~800 char pieces, only at sentence/paragraph
    boundaries, with ~100 chars of overlap between consecutive pieces."""
    text = text or ""
    if len(text) <= MAX_PROSE_CHARS:
        return [text] if text.strip() else []
    # Candidate break points: paragraph breaks, then sentence ends.
    pieces: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        if n - start <= MAX_PROSE_CHARS:
            pieces.append(text[start:])
            break
        window_end = start + MAX_PROSE_CHARS
        window = text[start:window_end]
        # Prefer a paragraph break, else a sentence end, inside the window.
        breaks = [m.end() for m in re.finditer(r"\n\s*\n", window)]
        if not breaks:
            breaks = [m.end() for m in _SENTENCE_END.finditer(window)]
        if not breaks:
            # Fall back to the last whitespace inside the window.
            ws = [m.end() for m in re.finditer(r"\s+", window)]
            breaks = ws
        if breaks:
            cut = breaks[-1]
        else:
            cut = MAX_PROSE_CHARS
        piece = text[start : start + cut]
        pieces.append(piece)
        # Next piece starts ~OVERLAP_CHARS before the cut, re-aligned to a
        # sentence/paragraph boundary at or after that point if possible.
        next_start = start + cut - OVERLAP_CHARS
        if next_start <= start:
            next_start = start + cut
        # Skip leading whitespace, then try to start at a sentence boundary
        # shortly after next_start so the overlap is a clean sentence start.
        rest = text[next_start : start + cut]
        m = _SENTENCE_END.search(rest)
        if m and m.end() < len(rest):
            next_start = next_start + m.end()
        else:
            while next_start < n and text[next_start] in " \t\n":
                next_start += 1
        if next_start <= start:
            next_start = start + cut
        start = next_start
    return [p for p in pieces if p.strip()]


def _split_table_rows(text: str) -> list[str]:
    """Split a table by whole rows only; never split a row across chunks."""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return []
    groups: list[str] = []
    current: list[str] = []
    cur_len = 0
    for line in lines:
        add = len(line) + 1
        if current and cur_len + add > MAX_PROSE_CHARS:
            groups.append("\n".join(current))
            current, cur_len = [], 0
        current.append(line)
        cur_len += add
    if current:
        groups.append("\n".join(current))
    return groups


def _table_columns(block: dict, text: str) -> list[str]:
    cols = block.get("columns") or block.get("headers") or []
    if cols:
        return [str(c) for c in cols]
    # Infer columns from the first row (pipe- or tab-separated).
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        if "|" in line:
            return [c.strip() for c in line.strip().strip("|").split("|") if c.strip()]
        if "\t" in line:
            return [c.strip() for c in line.split("\t") if c.strip()]
        break
    return []


def _code_symbols(block: dict, text: str) -> list[str]:
    syms = block.get("code_symbols") or block.get("symbols") or []
    if syms:
        out = []
        for s in syms:
            out.append(s.get("name") if isinstance(s, dict) else str(s))
        return out
    # Fall back to defined names in the code itself.
    return sorted(set(re.findall(r"(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", text or "")))


def _split_code(text: str) -> list[str]:
    """Split long code only at line boundaries."""
    if len(text or "") <= MAX_PROSE_CHARS:
        return [text] if (text or "").strip() else []
    lines = text.splitlines(keepends=True)
    groups: list[str] = []
    current: list[str] = []
    cur_len = 0
    for line in lines:
        if current and cur_len + len(line) > MAX_PROSE_CHARS:
            groups.append("".join(current))
            current, cur_len = [], 0
        current.append(line)
        cur_len += len(line)
    if current:
        groups.append("".join(current))
    return groups


class Chunker:
    """Hierarchical, structure-aware chunker."""

    def __init__(self, max_chars: int = MAX_PROSE_CHARS, overlap_chars: int = OVERLAP_CHARS):
        self.max_chars = max_chars
        self.overlap_chars = overlap_chars

    def chunk_document(self, doc: dict) -> list[dict]:
        doc_sha = doc.get("sha256") or doc.get("document_sha256") or ""
        if not doc_sha:
            doc_sha = _sha(doc.get("text", "") or str(doc.get("source_path", "")))
        source_path = doc.get("source_path", "")
        chunks: list[dict] = []
        offset = 0  # running char offset in the logical document text

        def emit(kind: str, text: str, heading_path: list[str], page_start, page_end,
                 line_start: int, line_end: int, table_columns=None, code_symbols=None):
            nonlocal offset
            if not (text or "").strip():
                return None
            start, end = offset, offset + len(text)
            offset = end + 1  # separator between units
            chunk_id = _sha(f"{doc_sha}:{kind}:{start}:{end}")
            chunk = {
                "id": chunk_id,
                "document_sha256": doc_sha,
                "source_path": source_path,
                "kind": kind,
                "heading_path": list(heading_path or []),
                "text": text,
                "page_start": page_start,
                "page_end": page_end,
                "line_start": line_start,
                "line_end": line_end,
                "structural_signature": {
                    "heading_tokens": _heading_tokens(heading_path),
                    "table_columns": list(table_columns or []),
                    "code_symbols": list(code_symbols or []),
                    "token_count": len(_tokens(text)),
                },
            }
            chunks.append(chunk)
            return chunk

        def emit_text_unit(kind: str, text: str, heading_path, page_start, page_end,
                           line_start: int, table_columns=None, code_symbols=None):
            """Split one unit (never crossing its boundary) and emit chunks."""
            if kind == "table":
                pieces = _split_table_rows(text)
            elif kind == "code":
                pieces = _split_code(text)
            elif kind == "heading":
                pieces = [text]
            else:
                pieces = _split_prose(text)
            line = line_start
            for piece in pieces:
                nlines = piece.count("\n")
                emit(kind, piece, heading_path, page_start, page_end,
                     line, line + nlines, table_columns, code_symbols)
                # Advance the line cursor by the non-overlapping part.
                line = line + max(nlines, 0)

        # --- pages: [{page_number, blocks: [{kind, text, heading, ...}]}] ---
        if doc.get("pages"):
            heading_path: list[str] = []
            for page in doc["pages"]:
                page_no = page.get("page_number", page.get("page", 1))
                blocks = page.get("blocks") or page.get("content") or []
                if isinstance(blocks, str):
                    blocks = [{"kind": "prose", "text": blocks}]
                line = 1
                for block in blocks:
                    if isinstance(block, str):
                        block = {"kind": "prose", "text": block}
                    bkind = (block.get("kind") or "prose").lower()
                    btext = block.get("text", "")
                    bheading = block.get("heading") or block.get("heading_path")
                    if bkind == "heading":
                        heading_path = list(bheading) if isinstance(bheading, list) else [btext.strip()]
                        emit_text_unit("heading", btext, heading_path, page_no, page_no, line)
                        line += btext.count("\n") + 1
                        continue
                    if bheading:
                        hp = list(bheading) if isinstance(bheading, list) else [bheading]
                    else:
                        hp = list(heading_path)
                    blines = block.get("line_start"), block.get("line_end")
                    ls = int(blines[0]) if blines[0] is not None else line
                    if bkind == "table":
                        cols = _table_columns(block, btext)
                        emit_text_unit("table", btext, hp, page_no, page_no, ls,
                                       table_columns=cols)
                    elif bkind == "code":
                        syms = _code_symbols(block, btext)
                        emit_text_unit("code", btext, hp, page_no, page_no, ls,
                                       code_symbols=syms)
                    else:
                        emit_text_unit("prose", btext, hp, page_no, page_no, ls)
                    line = ls + btext.count("\n") + 1
            return chunks

        # --- sections: [{heading/heading_path, text, level}] ---
        if doc.get("sections"):
            for sec in doc["sections"]:
                hp = sec.get("heading_path")
                if hp is None:
                    h = sec.get("heading") or sec.get("title") or ""
                    hp = [h] if h else []
                hp = list(hp)
                text = sec.get("text", "")
                ls = int(sec.get("line_start") or 1)
                ps = sec.get("page_start")
                pe = sec.get("page_end", ps)
                if hp:
                    emit_text_unit("heading", hp[-1], hp, ps, pe, ls)
                emit_text_unit("prose", text, hp, ps, pe, ls)
            return chunks

        # --- symbols: [{name, kind, text/code, line_start, ...}] ---
        if doc.get("symbols"):
            for sym in doc["symbols"]:
                text = sym.get("text") or sym.get("code") or ""
                name = sym.get("name", "")
                hp = list(sym.get("heading_path") or ([name] if name else []))
                ls = int(sym.get("line_start") or 1)
                le = int(sym.get("line_end") or ls + text.count("\n"))
                emit_text_unit("code", text, hp, sym.get("page_start"), sym.get("page_end"),
                               ls, code_symbols=[name] if name else [])
            return chunks

        # --- plain text ---
        text = doc.get("text", "") or ""
        if text.strip():
            emit_text_unit("prose", text, [], doc.get("page_start"),
                           doc.get("page_end"), int(doc.get("line_start") or 1))
        return chunks


def chunk_document(doc: dict, **kwargs) -> list[dict]:
    """Convenience wrapper around :class:`Chunker`."""
    return Chunker(**kwargs).chunk_document(doc)


__all__ = ["Chunker", "chunk_document", "MAX_PROSE_CHARS", "OVERLAP_CHARS"]
