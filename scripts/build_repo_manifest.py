#!/usr/bin/env python3
"""Generate docs/data/repo-manifest.json indexing all files in the John-John repo."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "data" / "repo-manifest.json"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}
TEXT_EXTS = {
    ".md", ".txt", ".py", ".ts", ".tsx", ".js", ".jsx", ".html", ".css",
    ".json", ".yml", ".yaml", ".sql", ".sh", ".toml", ".cfg", ".ini", ""
}


def build_manifest() -> dict:
    files = []
    folder_counts: Counter[str] = Counter()
    total_bytes = 0
    total_lines = 0

    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        folder = rel.parts[0] if len(rel.parts) > 1 else "root"
        size = p.stat().st_size
        total_bytes += size
        lines = 0
        if p.suffix.lower() in TEXT_EXTS or p.name in {"LICENSE", ".nojekyll", ".gitignore"}:
            try:
                lines = len(p.read_text(encoding="utf-8", errors="ignore").splitlines())
            except OSError:
                lines = 0
        total_lines += lines
        folder_counts[folder] += 1
        files.append({
            "path": str(rel).replace("\\", "/"),
            "folder": folder,
            "ext": p.suffix.lower() or "file",
            "size_bytes": size,
            "lines": lines,
        })

    manifest = {
        "total_files": len(files),
        "total_bytes": total_bytes,
        "total_lines": total_lines,
        "folders": dict(sorted(folder_counts.items())),
        "files": files,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    m = build_manifest()
    print(f"Wrote {OUT}: {m['total_files']} files, {m['total_lines']} lines, {m['total_bytes']} bytes")
    print("Folders:", m["folders"])
