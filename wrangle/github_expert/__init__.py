"""github_expert: discovery, manifests, and dry-run-safe GitHub sync.

Local-first: everything here works from files on disk. No network calls
are made except through :class:`GitHubSync.execute`, which only runs when
explicitly enabled (dry_run=False AND WRANGLE_ALLOW_GITHUB_WRITE=1) and
only via the ``gh`` CLI. No tokens are ever read, stored, or passed.
"""

from .discovery import discover_local_repos, index_repos, parse_repo_list
from .manifests import build_catalog_json, build_index_md, build_mermaid
from .sync import GitHubSync

__all__ = [
    "GitHubSync",
    "build_catalog_json",
    "build_index_md",
    "build_mermaid",
    "discover_local_repos",
    "index_repos",
    "parse_repo_list",
]
