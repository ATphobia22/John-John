#!/usr/bin/env python3
"""Rebuild docs/data/collection.json from inventories. No network, no secrets."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS_FILE = ROOT / "inventories" / "github-repos-list.txt"
GOALS_FILE = ROOT / "inventories" / "goals-list.txt"
OUT = ROOT / "docs" / "data" / "collection.json"

CATEGORIES = {
    "tri-state": ["Tri-State", "HomeSweetHome", "PTDT", "Grant", "TSM", "Posey"],
    "energy": ["Tucker-PCM", "Tucker-Power", "Power"],
    "health": ["TMRDS", "I-CARE", "cure"],
    "music": ["Oak-Grove", "Slim"],
    "ai": ["godfirst", "Cortona", "Quantum", "vibe", "agent"],
    "geospatial": ["satsearch", "ResoThreeD", "PolySculpt", "3d", "Tiles"],
    "family": ["MiniDeni", "Mini-Deni"],
    "business": ["b2b", "python-b2b", "scraper"],
}


def parse_repos(text: str) -> list[dict]:
    repos = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.lower().startswith("total"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        full = parts[0]
        name = full.split("/")[-1] if "/" in full else full
        meta: dict = {}
        desc = ""
        for p in parts[1:]:
            if p.startswith("private="):
                meta["private"] = p.split("=", 1)[1].lower() == "true"
            elif p.startswith("lang="):
                lang = p.split("=", 1)[1]
                meta["lang"] = None if lang in ("None", "null", "") else lang
            elif p.startswith("updated="):
                meta["updated"] = p.split("=", 1)[1][:10]
            elif p.startswith("created="):
                meta["created"] = p.split("=", 1)[1][:10]
            else:
                desc = p
        private = bool(meta.get("private", False))
        tags = []
        for cat, keys in CATEGORIES.items():
            if any(k.lower() in name.lower() or k.lower() in desc.lower() for k in keys):
                tags.append(cat)
        if not tags:
            tags = ["other"]
        repos.append(
            {
                "name": name,
                "full_name": full if "/" in full else f"ATphobia22/{name}",
                "private": private,
                "language": meta.get("lang"),
                "updated": meta.get("updated"),
                "created": meta.get("created"),
                "description": desc,
                "url": None if private else f"https://github.com/ATphobia22/{name}",
                "category": "private" if private else "public",
                "tags": tags,
            }
        )
    return repos


def main() -> None:
    repos_text = REPOS_FILE.read_text(encoding="utf-8") if REPOS_FILE.exists() else ""
    goals_text = GOALS_FILE.read_text(encoding="utf-8") if GOALS_FILE.exists() else ""
    repos = parse_repos(repos_text)
    goals = [g.strip() for g in goals_text.splitlines() if g.strip()]
    payload = {
        "repos": repos,
        "goals": goals,
        "stats": {
            "repos": len(repos),
            "public": sum(1 for r in repos if not r["private"]),
            "private": sum(1 for r in repos if r["private"]),
            "goals": len(goals),
            "drive_items": 2670,
            "drive_gb": 26.8,
            "local_files": 669,
            "local_gb": 2.5,
            "built": date.today().isoformat(),
            "owner": "Anthony John Tucker",
            "handle": "ATphobia22",
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(repos)} repos, {len(goals)} goals)")


if __name__ == "__main__":
    main()
