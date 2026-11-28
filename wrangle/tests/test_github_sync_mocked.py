"""Tests for github_expert: parsing, manifests, dry-run sync.

subprocess is mocked wherever execution is involved; these tests never
touch the network or a real GitHub account.
"""

from __future__ import annotations

import json
import os
from unittest import mock

import pytest

from github_expert.discovery import discover_local_repos, index_repos, parse_repo_list
from github_expert.manifests import build_catalog_json, build_index_md, build_mermaid
from github_expert.sync import GitHubSync

SAMPLE_LIST = """\
ATphobia22/Tri-State-Systems-Manager | private=False | lang=Jupyter Notebook | updated=2026-11-25T09:46:11Z | created=2026-08-19T15:31:36Z | Tri-State Systems Manager
ATphobia22/MiniDeniMakeup | private=True | lang=TypeScript | updated=2026-05-26T15:07:49Z | created=2026-05-23T15:10:02Z | For my Daughter
ATphobia22/John-John | private=False | lang=None | updated=2026-11-28T13:19:59Z | created=2026-11-28T13:19:56Z | Everything that ive been doing.
ATphobia22/PlainRepo
# a comment line

"""


@pytest.fixture()
def sample_list_file(tmp_path):
    path = tmp_path / "github-repos-list.txt"
    path.write_text(SAMPLE_LIST, encoding="utf-8")
    return path


def test_parse_repo_list_parses_sample_file(sample_list_file):
    repos = parse_repo_list(sample_list_file)
    assert len(repos) == 4
    by_name = {r["name"]: r for r in repos}
    tsm = by_name["Tri-State-Systems-Manager"]
    assert tsm["full_name"] == "ATphobia22/Tri-State-Systems-Manager"
    assert tsm["owner"] == "ATphobia22"
    assert tsm["private"] is False
    assert tsm["language"] == "Jupyter Notebook"
    assert tsm["updated"] == "2026-11-25T09:46:11Z"
    assert "Tri-State Systems Manager" in tsm["description"]
    assert by_name["MiniDeniMakeup"]["private"] is True
    assert by_name["John-John"]["language"] is None
    plain = by_name["PlainRepo"]
    assert plain["full_name"] == "ATphobia22/PlainRepo"
    assert plain["private"] is False
    assert plain["language"] is None


def test_parse_repo_list_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        parse_repo_list(tmp_path / "nope.txt")


def test_index_repos_counts(sample_list_file):
    summary = index_repos(parse_repo_list(sample_list_file))
    assert summary["total"] == 4
    assert summary["public"] == 3
    assert summary["private"] == 1
    assert summary["by_language"]["TypeScript"] == 1
    assert summary["by_language"]["Unknown"] == 2


def test_discover_local_repos_finds_git_dirs(tmp_path):
    (tmp_path / "a" / ".git").mkdir(parents=True)
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "nested" / ".git").mkdir(parents=True)  # inside a repo: not separate
    found = discover_local_repos(tmp_path)
    assert [r["name"] for r in found] == ["a"]
    assert found[0]["path"] == str(tmp_path / "a")


def test_build_mermaid_one_node_per_repo_and_real_edges_only(sample_list_file):
    repos = parse_repo_list(sample_list_file)
    mermaid = build_mermaid(repos)
    assert mermaid.startswith("graph TD")
    for repo in repos:
        assert repo["full_name"] in mermaid
    # John-John collects all: edges from John-John to each other repo.
    assert "ATphobia22_John_John" in mermaid
    assert mermaid.count("-->") == 3
    # No edge is invented between two non-collector repos.
    assert "ATphobia22_Tri_State_Systems_Manager --> ATphobia22_MiniDeniMakeup" not in mermaid


def test_build_mermaid_no_collector_no_edges():
    repos = [{"full_name": "a/one", "name": "one"}, {"full_name": "a/two", "name": "two"}]
    assert "-->" not in build_mermaid(repos)


def test_build_index_md_contains_repos_and_mermaid(sample_list_file):
    repos = parse_repo_list(sample_list_file)
    clusters = [{"name": "flood", "members": ["ATphobia22/Tri-State-Systems-Manager"]}]
    md = build_index_md(repos, clusters, drive_summary={"files": 12})
    for repo in repos:
        assert repo["full_name"] in md
    assert "```mermaid" in md
    assert "graph TD" in md
    assert "### flood" in md
    assert "ATphobia22/Tri-State-Systems-Manager" in md
    assert "Total repositories: 4" in md


def test_build_catalog_json_is_serializable(sample_list_file):
    repos = parse_repo_list(sample_list_file)
    catalog = build_catalog_json(repos, clusters=[])
    json.dumps(catalog)  # must not raise
    assert catalog["total"] == 4
    assert catalog["private"] == 1
    assert len(catalog["repos"]) == 4
    assert catalog["repos"][0]["full_name"].startswith("ATphobia22/")


def test_github_sync_dry_run_returns_plan_and_does_not_call_subprocess(sample_list_file):
    repos = parse_repo_list(sample_list_file)
    sync = GitHubSync(dry_run=True)
    with mock.patch("github_expert.sync.subprocess.run") as run:
        branch_plan = sync.plan_branch(repos[0]["full_name"], "wrangle/index")
        commit_plan = sync.plan_commit(["INDEX.md"], "Add index")
        pr_plan = sync.create_pr_plan(repos[0]["full_name"], "wrangle/index", "Add index", "body")
        run.assert_not_called()
    assert branch_plan["action"] == "create_branch"
    assert branch_plan["branch"] == "wrangle/index"
    assert branch_plan["dry_run"] is True
    assert commit_plan["action"] == "commit"
    assert commit_plan["files"] == ["INDEX.md"]
    assert pr_plan["action"] == "create_pr"
    assert pr_plan["title"] == "Add index"
    # Executing a dry-run plan must not call subprocess either.
    with mock.patch("github_expert.sync.subprocess.run") as run:
        with pytest.raises(RuntimeError, match="dry-run"):
            sync.execute(branch_plan)
        run.assert_not_called()


def test_github_sync_execute_without_env_flag_raises(sample_list_file, monkeypatch):
    monkeypatch.delenv("WRANGLE_ALLOW_GITHUB_WRITE", raising=False)
    sync = GitHubSync(dry_run=False)
    plan = sync.create_pr_plan("ATphobia22/John-John", "wrangle/index", "Add index")
    with mock.patch("github_expert.sync.subprocess.run") as run:
        with pytest.raises(RuntimeError, match="WRANGLE_ALLOW_GITHUB_WRITE"):
            sync.execute(plan)
        run.assert_not_called()


def test_github_sync_execute_with_env_flag_uses_gh(monkeypatch):
    monkeypatch.setenv("WRANGLE_ALLOW_GITHUB_WRITE", "1")
    sync = GitHubSync(dry_run=False)
    plan = sync.create_pr_plan("ATphobia22/John-John", "wrangle/index", "Add index", "body")
    fake = mock.Mock(returncode=0, stdout="https://github.com/x/y/pull/1\n", stderr="")
    with mock.patch("github_expert.sync.subprocess.run", return_value=fake) as run:
        with mock.patch("github_expert.sync.shutil.which", return_value="/usr/bin/gh"):
            result = sync.execute(plan)
    assert result["executed"] is True
    assert run.call_args[0][0][0] == "gh"
    assert "pr" in run.call_args[0][0]


def test_github_sync_execute_missing_gh_raises(monkeypatch):
    monkeypatch.setenv("WRANGLE_ALLOW_GITHUB_WRITE", "1")
    sync = GitHubSync(dry_run=False)
    plan = sync.create_pr_plan("ATphobia22/John-John", "wrangle/index", "Add index")
    with mock.patch("github_expert.sync.shutil.which", return_value=None):
        with pytest.raises(RuntimeError, match="'gh' CLI"):
            sync.execute(plan)
