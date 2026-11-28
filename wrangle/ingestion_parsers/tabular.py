"""CSV / JSON normalizer.

Uses pandas when available, otherwise the stdlib ``csv``/``json`` modules.
Encoding is auto-detected (chardet, else charset-normalizer, else UTF-8)
and text is repaired with ftfy. Returns::

    {"columns": [...], "rows": [dict, ...], "dtypes": {col: kind},
     "row_count": int}
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Optional

from data_wrangling.cleaning import detect_encoding, fix_text

try:
    import pandas as _pd
except ImportError:  # pragma: no cover - pandas not in the venv
    _pd = None

_MISSING = {"", "null", "NULL", "None", "none", "N/A", "n/a", "NA", "na", "-"}


def _clean_value(value: Any) -> Any:
    if isinstance(value, str):
        fixed = fix_text(value).strip()
        return None if fixed in _MISSING else fixed
    return value


def _infer_dtype(values: list[Any]) -> str:
    """Infer a column dtype from its non-null values."""
    present = [v for v in values if v is not None]
    if not present:
        return "str"
    if all(isinstance(v, bool) for v in present):
        return "bool"
    if all(isinstance(v, int) and not isinstance(v, bool) for v in present):
        return "int"
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in present):
        return "float"
    if all(isinstance(v, str) for v in present):
        from data_wrangling.cleaning import canonicalize_date

        if all(canonicalize_date(v) is not None for v in present):
            return "date"
        if all(v.lower() in ("true", "false", "yes", "no") for v in present):
            return "bool"
        return "str"
    return "str"


def _normalize_rows(columns: list[str], raw_rows: list[dict]) -> dict:
    rows: list[dict] = []
    for raw in raw_rows:
        row = {col: _clean_value(raw.get(col)) for col in columns}
        rows.append(row)
    dtypes = {
        col: _infer_dtype([row[col] for row in rows]) for col in columns
    }
    return {"columns": columns, "rows": rows, "dtypes": dtypes,
            "row_count": len(rows)}


def _read_text(path: str | Path) -> str:
    raw = Path(path).read_bytes()
    return fix_text(raw, encoding=detect_encoding(raw))


def normalize_csv(path: str | Path) -> dict:
    """Normalize a CSV file (sniffs delimiter, handles encoding/mojibake)."""
    text = _read_text(path)
    if _pd is not None:
        frame = _pd.read_csv(
            io.StringIO(text), dtype=str, keep_default_na=False
        )
        columns = [str(c) for c in frame.columns]
        raw_rows = [
            {col: frame.iloc[i][col] for col in frame.columns}
            for i in range(len(frame))
        ]
        return _normalize_rows(columns, raw_rows)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    columns = list(reader.fieldnames or [])
    return _normalize_rows(columns, [dict(r) for r in reader])


def normalize_json(path: str | Path) -> dict:
    """Normalize a JSON file: a list of objects, or a single object, or an
    object wrapping a list under its first list-valued key."""
    text = _read_text(path)
    data = json.loads(text)
    if isinstance(data, dict):
        list_values = [v for v in data.values() if isinstance(v, list)]
        if list_values and all(isinstance(item, dict) for item in list_values[0]):
            data = list_values[0]
        else:
            data = [data]
    if not isinstance(data, list):
        raise ValueError(f"unsupported JSON top-level type: {type(data).__name__}")
    if not data:
        return {"columns": [], "rows": [], "dtypes": {}, "row_count": 0}
    if not all(isinstance(item, dict) for item in data):
        data = [{"value": item} for item in data]
    columns: list[str] = []
    for item in data:
        for key in item:
            if key not in columns:
                columns.append(key)
    return _normalize_rows(columns, data)


def normalize_tabular(path: str | Path) -> dict:
    """Dispatch on extension: ``.csv``/``.tsv`` -> CSV, ``.json`` -> JSON."""
    suffix = Path(path).suffix.lower()
    if suffix == ".json":
        return normalize_json(path)
    if suffix in (".csv", ".tsv", ".txt"):
        return normalize_csv(path)
    raise ValueError(f"unsupported tabular format: {suffix or str(path)}")
