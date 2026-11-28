"""Dry-run-safe GitHub sync planning and execution.

Default is dry-run: :meth:`GitHubSync.execute` refuses to run anything
unless the instance was created with ``dry_run=False`` AND the
environment variable ``WRANGLE_ALLOW_GITHUB_WRITE=1`` is set. All
execution goes through the ``gh`` CLI via :mod:`subprocess`; no tokens
are ever read, stored, or passed on any command line.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


class GitHubSync:
    """Plan GitHub branch/commit/PR work; execute only when explicitly allowed."""

    def __init__(self, dry_run: bool = True) -> None:
        self.dry_run = dry_run

    # -- planning (never touches the network or the filesystem) ----------

    def plan_branch(self, repo: str, name: str) -> dict[str, Any]:
        """Plan creating branch ``name`` on ``repo`` (``owner/name``)."""
        if "/" not in repo:
            raise ValueError(f"repo must look like 'owner/name', got {repo!r}")
        if not name:
            raise ValueError("branch name must not be empty")
        return {
            "action": "create_branch",
            "repo": repo,
            "branch": name,
            "dry_run": self.dry_run,
            "commands": [
                ["gh", "api", f"repos/{repo}/git/ref/heads/main", "--jq", ".object.sha"],
                [
                    "gh", "api", f"repos/{repo}/git/refs",
                    "--method", "POST",
                    "-f", f"ref=refs/heads/{name}",
                    "-f", "sha=<main-sha>",
                ],
            ],
            "description": f"Create branch {name!r} on {repo} from main.",
        }

    def plan_commit(self, files: list[str], message: str) -> dict[str, Any]:
        """Plan committing ``files`` with ``message`` via the GitHub API."""
        if not files:
            raise ValueError("plan_commit needs at least one file")
        if not message:
            raise ValueError("commit message must not be empty")
        return {
            "action": "commit",
            "files": list(files),
            "message": message,
            "dry_run": self.dry_run,
            "commands": [
                ["gh", "api", "repos/<owner>/<name>/contents/<path>",
                 "--method", "PUT", "-f", f"message={message}"]
                for _ in files
            ],
            "description": f"Commit {len(files)} file(s): {message}",
        }

    def create_pr_plan(
        self, repo: str, branch: str, title: str, body: str = ""
    ) -> dict[str, Any]:
        """Plan a pull request from ``branch`` into the default branch."""
        if "/" not in repo:
            raise ValueError(f"repo must look like 'owner/name', got {repo!r}")
        if not branch or not title:
            raise ValueError("branch and title must not be empty")
        return {
            "action": "create_pr",
            "repo": repo,
            "branch": branch,
            "title": title,
            "body": body,
            "dry_run": self.dry_run,
            "commands": [
                ["gh", "pr", "create", "--repo", repo, "--head", branch,
                 "--title", title, "--body", body]
            ],
            "description": f"Open PR {title!r} from {branch!r} on {repo}.",
        }

    # -- execution (gated) ------------------------------------------------

    def _check_execute_allowed(self) -> None:
        if self.dry_run:
            raise RuntimeError(
                "GitHubSync is in dry-run mode: refusing to execute. "
                "Create GitHubSync(dry_run=False) and set "
                "WRANGLE_ALLOW_GITHUB_WRITE=1 to allow real writes."
            )
        if os.environ.get("WRANGLE_ALLOW_GITHUB_WRITE") != "1":
            raise RuntimeError(
                "Refusing to execute GitHub writes: environment variable "
                "WRANGLE_ALLOW_GITHUB_WRITE is not set to '1'. "
                "Set it explicitly to allow real writes."
            )
        if shutil.which("gh") is None:
            raise RuntimeError(
                "Cannot execute GitHub writes: the 'gh' CLI was not found "
                "on PATH. Install GitHub CLI (https://cli.github.com/) and "
                "authenticate with `gh auth login` first."
            )

    @staticmethod
    def _run(argv: list[str]) -> dict[str, Any]:
        result = subprocess.run(argv, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(
                f"Command failed ({result.returncode}): {' '.join(argv)}\n"
                f"stderr: {result.stderr.strip()}"
            )
        return {"argv": argv, "returncode": result.returncode, "stdout": result.stdout.strip()}

    def execute(self, plan: dict[str, Any]) -> dict[str, Any]:
        """Execute a plan produced by plan_branch/plan_commit/create_pr_plan.

        Only runs when dry_run is False AND WRANGLE_ALLOW_GITHUB_WRITE=1;
        otherwise raises RuntimeError. Uses the ``gh`` CLI only.
        """
        self._check_execute_allowed()
        action = plan.get("action")
        results: list[dict[str, Any]] = []
        if action == "create_branch":
            repo, branch = plan["repo"], plan["branch"]
            sha_result = self._run(
                ["gh", "api", f"repos/{repo}/git/ref/heads/main", "--jq", ".object.sha"]
            )
            sha = sha_result["stdout"].strip()
            if not sha:
                raise RuntimeError(f"Could not resolve main SHA for {repo}.")
            results.append(sha_result)
            results.append(self._run([
                "gh", "api", f"repos/{repo}/git/refs",
                "--method", "POST",
                "-f", f"ref=refs/heads/{branch}",
                "-f", f"sha={sha}",
            ]))
        elif action == "create_pr":
            results.append(self._run([
                "gh", "pr", "create", "--repo", plan["repo"],
                "--head", plan["branch"], "--title", plan["title"],
                "--body", plan.get("body", ""),
            ]))
        elif action == "commit":
            repo = plan.get("repo")
            if not repo:
                raise RuntimeError(
                    "Commit plan has no 'repo' set: plan_commit plans need "
                    "'repo' added (owner/name) before execution."
                )
            for rel_path in plan["files"]:
                data = Path(rel_path).read_bytes()
                encoded = base64.b64encode(data).decode("ascii")
                payload = {
                    "message": plan["message"],
                    "content": encoded,
                }
                results.append(self._run_with_input(
                    ["gh", "api", f"repos/{repo}/contents/{rel_path}",
                     "--method", "PUT", "--input", "-"],
                    json.dumps(payload),
                ))
        else:
            raise RuntimeError(f"Unknown plan action: {action!r}")
        return {"executed": True, "plan": plan, "results": results}

    @staticmethod
    def _run_with_input(argv: list[str], payload: str) -> dict[str, Any]:
        result = subprocess.run(
            argv, input=payload, capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Command failed ({result.returncode}): {' '.join(argv)}\n"
                f"stderr: {result.stderr.strip()}"
            )
        return {"argv": argv, "returncode": result.returncode, "stdout": result.stdout.strip()}
