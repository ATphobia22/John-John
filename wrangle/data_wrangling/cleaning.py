"""Text / date / unit / currency canonicalization.

Real implementations only: ftfy + chardet/charset-normalizer for text,
``datetime.strptime`` over a broad format list for dates, regex parsers for
units and currency. Unparseable input returns ``None`` -- never invented.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Optional, Tuple

import ftfy

try:  # chardet is the preferred detector; charset-normalizer is the fallback.
    import chardet as _chardet
except ImportError:  # pragma: no cover - venv now ships chardet
    _chardet = None

try:
    from charset_normalizer import from_bytes as _cn_from_bytes
except ImportError:  # pragma: no cover
    _cn_from_bytes = None


def detect_encoding(data: bytes) -> str:
    """Best-effort encoding name for raw bytes (never raises)."""
    if not data:
        return "utf-8"
    if _chardet is not None:
        try:
            result = _chardet.detect(data)
            encoding = (result or {}).get("encoding")
            confidence = (result or {}).get("confidence") or 0
            if encoding and confidence >= 0.5:
                return encoding
        except Exception:
            pass
    if _cn_from_bytes is not None:
        try:
            best = _cn_from_bytes(data).best()
            if best is not None and best.encoding:
                return best.encoding
        except Exception:
            pass
    return "utf-8"


def fix_text(text: bytes | str, encoding: Optional[str] = None) -> str:
    """Decode (if bytes), repair mojibake with ftfy, NFC-normalize.

    Returns a clean ``str``; empty input returns ``""``.
    """
    if isinstance(text, bytes):
        enc = encoding or detect_encoding(text)
        try:
            decoded = text.decode(enc)
        except (LookupError, UnicodeDecodeError):
            decoded = text.decode("utf-8", errors="replace")
    else:
        decoded = text
    fixed = ftfy.fix_text(decoded)
    return unicodedata.normalize("NFC", fixed)


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

_DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    "%Y%m%d",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%m/%d/%Y",
    "%m-%d-%Y",
    "%m.%d.%Y",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d %Y",
    "%b %d %Y",
    "%d %B, %Y",
    "%A, %B %d, %Y",
    "%Y-%m",
    "%m/%Y",
    "%B %Y",
    "%b %Y",
]

_MONTH_NAMES = (
    "january|february|march|april|may|june|july|august|september|october|"
    "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)


def canonicalize_date(value: datetime | str | None) -> Optional[str]:
    """Parse many date formats to ISO ``YYYY-MM-DD``; ``None`` if unparseable.

    Accepts ``datetime`` objects, ISO strings, US ``MM/DD/YYYY``,
    ``Month D, YYYY`` / ``D Month YYYY`` spellings, and compact ``YYYYMMDD``.
    Ambiguous numeric ``DD/MM`` vs ``MM/DD`` is resolved US-first
    (``MM/DD/YYYY``), matching the collection's US origin; a value whose
    first component exceeds 12 falls back to day-first.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    # ISO date or datetime straight from date.fromisoformat / datetime.
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    # Bare year-month / year handled above; anything else is unparseable.
    return None


def extract_dates(text: str) -> list[str]:
    """Find date-like substrings and return their ISO forms (deduped, in order)."""
    if not text:
        return []
    patterns = [
        r"\b\d{4}-\d{2}-\d{2}\b",
        r"\b\d{1,2}/\d{1,2}/\d{4}\b",
        r"\b\d{4}/\d{1,2}/\d{1,2}\b",
        rf"\b(?:{_MONTH_NAMES})\s+\d{{1,2}},?\s+\d{{4}}\b",
        rf"\b\d{{1,2}}\s+(?:{_MONTH_NAMES}),?\s+\d{{4}}\b",
    ]
    seen: list[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            iso = canonicalize_date(match.group(0))
            if iso and iso not in seen:
                seen.append(iso)
    return seen


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------

_LENGTH_UNITS = {
    "ft": "ft", "feet": "ft", "foot": "ft", "′": "ft", "'": "ft",
    "m": "m", "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "in": "in", "inch": "in", "inches": "in", "″": "in", '"': "in",
    "cm": "cm", "centimeter": "cm", "centimeters": "cm",
    "mm": "mm", "millimeter": "mm", "millimeters": "mm",
    "km": "km", "kilometer": "km", "kilometers": "km",
    "mi": "mi", "mile": "mi", "miles": "mi",
    "yd": "yd", "yard": "yd", "yards": "yd",
}

# metres -> feet etc. kept for callers that want conversion; canonicalize_unit
# itself preserves the stated magnitude and only normalizes the unit label.
_TO_FEET = {"ft": 1.0, "m": 3.28084, "in": 1.0 / 12.0, "cm": 0.0328084,
            "mm": 0.00328084, "km": 3280.84, "mi": 5280.0, "yd": 3.0}

_UNIT_RE = re.compile(
    r"^\s*([-+]?\d[\d,]*\.?\d*)\s*([a-zA-Z′″'\"]+)?\s*$"
)


def canonicalize_unit(value: str | int | float) -> Optional[Tuple[float, str]]:
    """Parse ``"12 feet"`` / ``"3.5 m"`` / ``42`` to ``(float, canonical unit)``.

    Length units normalize to ``ft``/``m``/``in``/``cm``/``mm``/``km``/``mi``/
    ``yd``; a bare number returns ``(value, "")``. Returns ``None`` when no
    number can be parsed. The magnitude is preserved (no silent conversion).
    """
    if isinstance(value, (int, float)):
        return (float(value), "")
    if not isinstance(value, str):
        return None
    match = _UNIT_RE.match(value.strip())
    if not match:
        return None
    number = float(match.group(1).replace(",", ""))
    raw_unit = (match.group(2) or "").strip().lower()
    if not raw_unit:
        return (number, "")
    canonical = _LENGTH_UNITS.get(raw_unit)
    if canonical is None:
        return (number, raw_unit)
    return (number, canonical)


def convert_length(value: float, from_unit: str, to_unit: str) -> Optional[float]:
    """Convert a length between canonical units (``ft``/``m``/...)."""
    src = _LENGTH_UNITS.get(from_unit.lower())
    dst = _LENGTH_UNITS.get(to_unit.lower())
    if src is None or dst is None:
        return None
    feet = value * _TO_FEET[src]
    return feet / _TO_FEET[dst]


# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------

_CURRENCY_RE = re.compile(
    r"""^\s*
        (?:(?P<prefix>USD|US\$|\$|€|£)\s*)?
        (?P<neg>\()?
        (?P<num>[-+]?\d[\d,]*\.?\d*)
        \s*(?P<suffix>[KMBkmb])?
        (?:\s*(?P<suffix2>USD|dollars?|euros?|pounds?))?
        \)?\s*$""",
    re.VERBOSE,
)

_SUFFIX_MULTIPLIER = {"k": 1_000.0, "m": 1_000_000.0, "b": 1_000_000_000.0}


def canonicalize_currency(value: str | int | float) -> Optional[float]:
    """Parse ``"$1,234.56"`` / ``"USD 2.5M"`` / ``"(300)"`` to a float in USD.

    Parentheses denote a negative amount (accounting style). ``K``/``M``/``B``
    suffixes scale the value. Returns ``None`` when unparseable.
    """
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    match = _CURRENCY_RE.match(text)
    if not match:
        return None
    number = float(match.group("num").replace(",", ""))
    suffix = (match.group("suffix") or "").lower()
    if suffix in _SUFFIX_MULTIPLIER:
        number *= _SUFFIX_MULTIPLIER[suffix]
    if match.group("neg") or number < 0:
        number = -abs(number)
    if text.startswith("-"):
        number = -abs(number)
    return number


def canonicalize_money(value: str | int | float) -> Optional[Tuple[float, str]]:
    """Like :func:`canonicalize_currency` but keeps the currency code.

    Returns ``(amount, "USD"|"EUR"|"GBP")``; defaults to ``"USD"`` when no
    symbol is present. ``None`` when unparseable.
    """
    amount = canonicalize_currency(value)
    if amount is None:
        return None
    if isinstance(value, str):
        if "€" in value or "EUR" in value.upper():
            return (amount, "EUR")
        if "£" in value or "GBP" in value.upper():
            return (amount, "GBP")
    return (amount, "USD")
