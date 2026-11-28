"""Label / summary helpers for clusters."""

from __future__ import annotations

import re


def make_label(terms) -> str:
    """Join the top terms into a short human-readable label."""
    terms = [str(t).strip() for t in (terms or []) if str(t).strip()]
    if not terms:
        return "untitled"
    return " / ".join(terms[:5])


def _first_sentence(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    m = re.search(r"[.!?](\s|$)", text)
    if m:
        return text[: m.start() + 1].strip()
    return text.split("\n", 1)[0].strip()


def make_summary(chunks) -> str:
    """First sentence of the largest chunk, plus the member count."""
    chunks = list(chunks or [])
    if not chunks:
        return "Empty cluster (0 chunks)."
    largest = max(chunks, key=lambda c: len(c.get("text", "")))
    sentence = _first_sentence(largest.get("text", ""))
    if not sentence:
        sentence = "(no text)"
    return f"{sentence} ({len(chunks)} chunk{'s' if len(chunks) != 1 else ''})"


__all__ = ["make_label", "make_summary"]
