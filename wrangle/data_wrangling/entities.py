"""Fuzzy entity resolution (RapidFuzz) and regex entity extraction."""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, Optional

from rapidfuzz import fuzz

from .cleaning import canonicalize_currency, canonicalize_date

DEFAULT_THRESHOLD = 85

# ---------------------------------------------------------------------------
# Regex entity extraction
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_MONEY_RE = re.compile(
    r"(?:USD\s*)?\$?\s*\(?\d[\d,]*\.?\d*\)?\s*(?:[KMB]\b|USD\b|dollars?\b)?",
    re.IGNORECASE,
)
# Decimal lat/lon pair, e.g. 37.845887,-88.005075 or "37.8459 N, 88.0051 W".
_COORD_PAIR_RE = re.compile(
    r"\b(-?\d{1,3}\.\d{3,})\s*°?\s*([NS])?\s*[,;]\s*(-?\d{1,3}\.\d{3,})\s*°?\s*([EW])?\b"
)
_COORD_SINGLE_RE = re.compile(
    r"\b(-?\d{1,3}\.\d{3,})\s*°\s*([NSEW])\b"
)
_FILE_REF_RE = re.compile(
    r"\b[\w./\\-]+\.(?:pdf|docx?|xlsx?|csv|json|txt|md|png|jpe?g|zip|tar\.gz|py|js|ts)\b",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{4}/\d{1,2}/\d{1,2}|"
    r"(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
    r"\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+"
    r"(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
    r",?\s+\d{4})\b",
    re.IGNORECASE,
)


def extract_entities(text: str) -> dict:
    """Extract dates, money, coordinates, emails, and file refs from text.

    Returns ``{"dates": [ISO ...], "money": [float ...], "coordinates":
    [(lat, lon), ...], "emails": [...], "file_refs": [...]}`` — all deduped,
    in order of first appearance. Nothing is invented: only regex matches
    present in the input are returned.
    """
    if not text:
        return {"dates": [], "money": [], "coordinates": [], "emails": [],
                "file_refs": []}

    dates: list[str] = []
    for match in _DATE_RE.finditer(text):
        iso = canonicalize_date(match.group(0))
        if iso and iso not in dates:
            dates.append(iso)

    money: list[float] = []
    for match in _MONEY_RE.finditer(text):
        raw = match.group(0).strip()
        # Require a currency marker or a thousands separator/decimal to avoid
        # sweeping up bare years and page numbers.
        if not re.search(r"[$€£]|USD|dollars?|\d,\d|\.\d{2}\b", raw, re.IGNORECASE):
            continue
        amount = canonicalize_currency(raw)
        if amount is not None and amount not in money:
            money.append(amount)

    coordinates: list[tuple] = []
    for match in _COORD_PAIR_RE.finditer(text):
        lat, lon = float(match.group(1)), float(match.group(3))
        if match.group(2) == "S":
            lat = -abs(lat)
        if match.group(4) == "W":
            lon = -abs(lon)
        pair = (round(lat, 6), round(lon, 6))
        if pair not in coordinates:
            coordinates.append(pair)

    emails = list(dict.fromkeys(_EMAIL_RE.findall(text)))
    file_refs = list(dict.fromkeys(_FILE_REF_RE.findall(text)))

    return {
        "dates": dates,
        "money": money,
        "coordinates": coordinates,
        "emails": emails,
        "file_refs": file_refs,
    }


# ---------------------------------------------------------------------------
# Fuzzy entity resolution
# ---------------------------------------------------------------------------

def _normalize_name(name: str) -> str:
    return " ".join(name.strip().lower().split())


def merge_aliases(
    names: Iterable[str], threshold: int = DEFAULT_THRESHOLD
) -> dict[str, list[str]]:
    """Group name variants whose RapidFuzz token_sort_ratio >= threshold.

    Returns ``{canonical: [alias, ...]}`` where the canonical is the most
    frequent variant in the group (ties broken by longest, then first seen).
    Comparison is order-insensitive (token_sort) so ``"Tucker, Anthony"``
    and ``"Anthony Tucker"`` merge.
    """
    counts = Counter(_normalize_name(n) for n in names if n and n.strip())
    # Keep a display form (first-seen original casing) per normalized name.
    display: dict[str, str] = {}
    for name in names:
        if not name or not name.strip():
            continue
        key = _normalize_name(name)
        display.setdefault(key, name.strip())

    groups: list[list[str]] = []
    for key in counts:
        placed = False
        for group in groups:
            if fuzz.token_sort_ratio(key, group[0]) >= threshold:
                group.append(key)
                placed = True
                break
        if not placed:
            groups.append([key])

    result: dict[str, list[str]] = {}
    for group in groups:
        canonical_key = max(
            group, key=lambda k: (counts[k], len(k), -group.index(k))
        )
        canonical = display[canonical_key]
        aliases = [display[k] for k in group]
        result[canonical] = aliases
    return result


def build_canonical_map(
    names: Iterable[str], threshold: int = DEFAULT_THRESHOLD
) -> dict[str, str]:
    """Build ``{alias -> canonical}`` from a list of entity name variants."""
    canonical_map: dict[str, str] = {}
    for canonical, aliases in merge_aliases(names, threshold).items():
        for alias in aliases:
            canonical_map[alias] = canonical
    return canonical_map


def resolve_entities(
    names: Iterable[str],
    canonical_map: dict[str, str],
    threshold: int = DEFAULT_THRESHOLD,
) -> list[str]:
    """Map each name to its canonical form via the map, with fuzzy fallback.

    Exact map hits win; otherwise the best token_sort_ratio match against a
    map key at or above ``threshold`` resolves it; unmatched names pass
    through unchanged.
    """
    resolved: list[str] = []
    keys = list(canonical_map.keys())
    for name in names:
        if name in canonical_map:
            resolved.append(canonical_map[name])
            continue
        best_key: Optional[str] = None
        best_score = 0
        for key in keys:
            score = fuzz.token_sort_ratio(name, key)
            if score > best_score:
                best_score, best_key = score, key
        if best_key is not None and best_score >= threshold:
            resolved.append(canonical_map[best_key])
        else:
            resolved.append(name)
    return resolved
