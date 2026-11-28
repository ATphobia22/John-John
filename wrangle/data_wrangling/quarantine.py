"""Quarantine log: append-only JSONL records for files that could not be
processed normally (corrupt files, unsupported archives, image-only PDF
pages without an OCR binary, ...)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


class QuarantineLog:
    """Append JSONL quarantine records to ``log_path``.

    Each record is ``{"path": str, "reason": str, "sha256": str | None,
    "timestamp": ISO-8601 UTC}``.
    """

    def __init__(self, log_path: str | Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        path: str | Path,
        reason: str,
        sha256: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> dict:
        record = {
            "path": str(path),
            "reason": reason,
            "sha256": sha256,
            "timestamp": timestamp
            or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def list_quarantine(self) -> list[dict]:
        """Return every quarantine record, oldest first. Missing/empty log -> []."""
        if not self.log_path.exists():
            return []
        records: list[dict] = []
        with open(self.log_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return records

    def __len__(self) -> int:
        return len(self.list_quarantine())


def default_log_path() -> Path:
    """Default quarantine log location: <wrangle root>/quarantine.jsonl."""
    return Path(__file__).resolve().parent.parent / "quarantine.jsonl"


def get_default_log() -> QuarantineLog:
    return QuarantineLog(default_log_path())
