"""Discover repositories from a list file and from local checkouts.

List-file format (one repo per line)::

    owner/repo | private=False | lang=Python | updated=... | created=... | description

Plain ``owner/repo`` lines are also accepted. Blank lines and lines
starting with ``#`` are skipped.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "1", "yes", "y"}


def _parse_repo_line(line: str) -> dict[str, Any] | None:
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    parts = [p.strip() for p in line.split("|")]
    full_name = parts[0].strip()
    if "/" not in full_name:
        return None
    owner, name = full_name.split("/", 1)
    owner, name = owner.strip(), name.strip()
    if not owner or not name:
        return None
    repo: dict[str, Any] = {
        "full_name": f"{owner}/{name}",
        "owner": owner,
        "name": name,
        "private": False,
        "language": None,
        "updated": None,
        "created": None,
        "description": "",
    }
    for part in parts[1:]:
        if "=" in part:
            key, _, value = part.partition("=")
            key, value = key.strip().lower(), value.strip()
            if key in {"private", "lang", "language", "updated", "created", "description", "desc"}:
                if key == "private":
                    repo["private"] = _parse_bool(value)
                elif key in {"lang", "language"}:
                    repo["language"] = None if value.lower() in {"none", "null", ""} else value
                elif key == "updated":
                    repo["updated"] = value or None
                elif key == "created":
                    repo["created"] = value or None
                elif key in {"description", "desc"}:
                    repo["description"] = value
                continue
        # Bare text after a "|" is the description (the list file's format).
        repo["description"] = part.strip() if not repo["description"] else f"{repo['description']} | {part.strip()}"
    return repo


def parse_repo_list(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    """Parse a repo list file into a list of repo dicts.

    Raises FileNotFoundError if ``path`` does not exist.
    """
    repos: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            repo = _parse_repo_line(line)
            if repo is not None:
                repos.append(repo)
    return repos


def discover_local_repos(root: str | os.PathLike[str]) -> list[dict[str, Any]]:
    """Scan ``root`` for directories containing a ``.git`` directory.

    Returns one dict per checkout: ``path``, ``name``, ``full_name``
    (the directory name, since a local checkout has no owner), and
    ``private`` is left as None (unknown from the filesystem alone).
    """
    root_path = Path(root)
    found: list[dict[str, Any]] = []
    if not root_path.is_dir():
        return found
    for dirpath, dirnames, _filenames in os.walk(root_path):
        # Do not descend into .git itself, and skip hidden/vendor trees.
        dirnames[:] = [d for d in dirnames if d != ".git" and not d.startswith(".")]
        if (Path(dirpath) / ".git").is_dir():
            name = Path(dirpath).name
            found.append(
                {
                    "path": str(Path(dirpath)),
                    "name": name,
                    "full_name": name,
                    "owner": None,
                    "private": None,
                    "language": None,
                    "updated": None,
                    "created": None,
                    "description": "",
                }
            )
            # Do not descend into a repo's subdirectories looking for more.
            dirnames[:] = []
    return sorted(found, key=lambda r: r["name"].lower())


def index_repos(repo_dicts: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarise repos: total, public/private counts, count by language."""
    by_language: dict[str, int] = {}
    private = 0
    for repo in repo_dicts:
        if repo.get("private"):
            private += 1
        lang = repo.get("language") or "Unknown"
        by_language[lang] = by_language.get(lang, 0) + 1
    total = len(repo_dicts)
    return {
        "total": total,
        "public": total - private,
        "private": private,
        "by_language": dict(sorted(by_language.items(), key=lambda kv: (-kv[1], kv[0]))),
    }
