"""Typer CLI: ``wrangle`` — ingest, cluster, search, github-sync."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import click
import typer
import typer.main as _typer_main
from click.core import UNSET
from pydantic import BaseModel, Field
from typer.core import TyperOption

# ---------------------------------------------------------------------------
# Compatibility shim: pinned typer 0.12.5 + click 8.5.1
#
# Two mismatches in this exact pair, both fixed here (not in the venv):
# 1. Typer passes flag_value=None for every option. Click 8.5's
#    _infer_flag_kind treats any non-UNSET flag_value as "this is a flag",
#    so value-taking options (e.g. --root) became valueless flags and
#    boolean --x/--y pairs failed with "Secondary flag is not valid for
#    non-boolean flag". Passing click's UNSET sentinel instead restores
#    correct behaviour (explicit flag_value=True/False is kept as-is).
# 2. TyperOption.get_help_record calls Parameter.make_metavar() with no
#    argument; Click 8.5 requires ctx, so every subcommand --help crashed.
#    Delegating to click.Option.get_help_record (which passes ctx) fixes it.
# ---------------------------------------------------------------------------


class _Click85TyperOption(TyperOption):
    """TyperOption fixed for click 8.5 (see note above)."""

    def __init__(self, *args, **kwargs):
        if kwargs.get("flag_value") is None:
            kwargs["flag_value"] = UNSET
        super().__init__(*args, **kwargs)

    def get_help_record(self, ctx):
        return click.Option.get_help_record(self, ctx)


_typer_main.TyperOption = _Click85TyperOption

from cli_api.helpers import ingest_directory, run_clustering, run_search
from github_expert.discovery import index_repos, parse_repo_list
from github_expert.manifests import build_catalog_json, build_index_md
from github_expert.sync import GitHubSync

app = typer.Typer(
    name="wrangle",
    help="Local-first wrangle system for the John-John collection.",
    # Pinned typer 0.12.5 + click 8.5.1: Typer's Rich help formatter calls
    # Parameter.make_metavar() without the ctx arg Click 8.5 requires, so
    # --help crashes with Rich markup enabled. Plain Click help works.
    rich_markup_mode=None,
)


class IngestOptions(BaseModel):
    root: str = Field(..., min_length=1)
    db: str = "./wrangle.db"
    out: str | None = None


class ClusterOptions(BaseModel):
    db: str = "./wrangle.db"
    threshold: float = Field(0.5, ge=0.0, le=1.0)


class SearchOptions(BaseModel):
    db: str = "./wrangle.db"
    query: str = Field(..., min_length=1)
    top_k: int = Field(5, ge=1, le=50)


def _fail(message: str) -> None:
    typer.echo(f"error: {message}", err=True)
    raise typer.Exit(code=1)


@app.command()
def ingest(
    root: Annotated[str, typer.Option("--root", help="Directory to ingest.")] = ".",
    db: Annotated[str, typer.Option("--db", help="SQLite DB path.")] = "./wrangle.db",
    out: Annotated[str | None, typer.Option("--out", help="Write the JSON summary to this file.")] = None,
) -> None:
    """Walk a directory, hash files, and store docs/blocks/embeddings in SQLite."""
    opts = IngestOptions(root=root, db=db, out=out)
    try:
        summary = ingest_directory(opts.root, opts.db)
    except RuntimeError as exc:
        _fail(str(exc))
        return
    text = json.dumps(summary, indent=2)
    if opts.out:
        Path(opts.out).write_text(text, encoding="utf-8")
        typer.echo(f"Wrote ingestion summary to {opts.out}")
    typer.echo(text)


@app.command()
def cluster(
    db: Annotated[str, typer.Option("--db", help="SQLite DB path.")] = "./wrangle.db",
    threshold: Annotated[float, typer.Option("--threshold", help="Similarity threshold 0-1.")] = 0.5,
) -> None:
    """Cluster stored blocks and persist the clusters in the DB."""
    opts = ClusterOptions(db=db, threshold=threshold)
    try:
        summary = run_clustering(opts.db, opts.threshold)
    except RuntimeError as exc:
        _fail(str(exc))
        return
    typer.echo(json.dumps(summary, indent=2))


@app.command()
def search(
    db: Annotated[str, typer.Option("--db", help="SQLite DB path.")] = "./wrangle.db",
    query: Annotated[str, typer.Option("--query", help="Search query text.")] = "",
    top_k: Annotated[int, typer.Option("--top-k", help="Maximum results.")] = 5,
    format: Annotated[str, typer.Option("--format", help="Output format: json or markdown.")] = "json",
) -> None:
    """Search the DB and print ranked citations as JSON or Markdown."""
    if not query:
        _fail("--query is required.")
        return
    opts = SearchOptions(db=db, query=query, top_k=top_k)
    if format not in {"json", "markdown"}:
        _fail("--format must be 'json' or 'markdown'.")
        return
    try:
        results = run_search(opts.db, opts.query, opts.top_k)
    except RuntimeError as exc:
        _fail(str(exc))
        return
    if format == "markdown":
        lines = [f"# Search results for: {opts.query}", ""]
        for i, r in enumerate(results, 1):
            lines.append(f"## {i}. {r.get('citation', 'unknown')} (score {r.get('score', 0):.3f})")
            lines.append("")
            lines.append(r.get("text", ""))
            lines.append("")
        typer.echo("\n".join(lines))
    else:
        typer.echo(json.dumps({"query": opts.query, "results": results}, indent=2))


@app.command(name="github-sync")
def github_sync(
    repos_file: Annotated[str, typer.Option("--repos-file", help="Path to github-repos-list.txt.")] = "github-repos-list.txt",
    dry_run: Annotated[bool, typer.Option("--dry-run/--execute", help="Dry-run (default) or execute via gh.")] = True,
    out_dir: Annotated[str, typer.Option("--out-dir", help="Directory to write INDEX.md and catalog.json into.")] = ".",
) -> None:
    """Parse the repo list, build INDEX.md + catalog, and plan GitHub sync work.

    Dry-run is the default: plans are printed, nothing is executed.
    ``--execute`` still requires WRANGLE_ALLOW_GITHUB_WRITE=1 and only
    ever runs the ``gh`` CLI.
    """
    repos_path = Path(repos_file)
    if not repos_path.is_file():
        _fail(f"Repos file not found: {repos_file}")
        return
    repos = parse_repo_list(repos_path)
    summary = index_repos(repos)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    index_md = build_index_md(repos, clusters=None, drive_summary=None)
    catalog = build_catalog_json(repos, clusters=None)
    (out_path / "INDEX.md").write_text(index_md, encoding="utf-8")
    (out_path / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    sync = GitHubSync(dry_run=dry_run)
    plans = []
    for repo in repos:
        if repo.get("name", "").lower() == "john-john":
            plans.append(sync.plan_branch(repo["full_name"], "wrangle/index"))
            plans.append(sync.create_pr_plan(
                repo["full_name"], "wrangle/index",
                "Add wrangle collection index",
                "Generated INDEX.md and catalog.json for the John-John collection.",
            ))
    typer.echo(json.dumps({
        "repos": summary,
        "index_md": str(out_path / "INDEX.md"),
        "catalog_json": str(out_path / "catalog.json"),
        "dry_run": dry_run,
        "plans": plans,
    }, indent=2))
    if not dry_run:
        for plan in plans:
            try:
                result = sync.execute(plan)
            except RuntimeError as exc:
                _fail(str(exc))
                return
            typer.echo(json.dumps(result, indent=2))


if __name__ == "__main__":
    app()
