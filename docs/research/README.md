# John-John
Everything that ive been doing.

This repo is Anthony John Tucker's master collection — every idea, every piece of code, every artifact, note, song, doc and project, gathered in one place, with nothing left out on purpose.

**Interactive GitHub Pages:** [https://atphobia22.github.io/John-John/](https://atphobia22.github.io/John-John/) — searchable repos, goals, inventories, and wrangle overview (built from the inventories; does not duplicate private contents).

> **First-time setup:** enable Pages — [PAGES_SETUP.md](PAGES_SETUP.md) (Settings → Pages → `main` + `/docs`). Until then the site URL may 404.

Start with **MASTER-COLLECTION.md**. It is the checked index for everything:

- **27 GitHub repos** under ATphobia22, including Tri-State Systems Manager, TMRDS, Tucker-PCM, Tucker Power, I-CARE, Oak-Grove-Slim, HomeSweetHome, and the Tri-State Grant Matrix
- **Google Drive: 2,670 items, 26.8 GB** — full item-by-item list in `inventories/drive-inventory.md`
- **Local uploads: 669 files, 2.5 GB** — full list in `inventories/local-uploads-list.txt`
- **22 tracked goals / projects** — list in `inventories/goals-list.txt`

Large files (terrain parts up to 895 MB, UnrealEngine-release.zip 734 MB, and other files over GitHub's 100 MB per-file limit) are listed with their Drive links in the inventory, not embedded in git. That keeps the repo pushable and honest about where the big files live.

**1 more iCloud Drive, 3 Google , 2 Microsoft accounts are the pieces still missing.** Muse has no iCloud Drive connector and Apple publishes no public API for it. See `inventories/icloud-access-report.md` for the check, and `MASTER-COLLECTION.md` §5 for the one-step fix: copy the iCloud Drive folders into Google Drive from the Files app on iPhone, then the inventory can be re-run and folded in.

## Biography in Code (2019–2026)

Read **[BIOGRAPHY-IN-CODE.md](BIOGRAPHY-IN-CODE.md)** — *Building 1.16 Million Lines Against the Odds (2019–2026)* — documenting how **1,164,239 lines of original code** across **7,648 files**, **27 repositories**, **59 NotebookLM corpora (2,414 sources / 91.09M tokens)**, and **1,310+ Google Drive systems** were built on an **iPhone 11** with free software and no Wi-Fi, serving **3 states and 9 counties** along the **Ohio–Wabash Confluence**.

## Ops (site, automation, agents)

| Doc / path | Purpose |
|------------|---------|
| [PAGES_SETUP.md](PAGES_SETUP.md) | Enable GitHub Pages (`main` + `/docs` or Actions) |
| [GITHUB_APP_DESIGN.md](GITHUB_APP_DESIGN.md) | Optional App design — metadata-only bot, least privilege |
| [CODESACES.md](CODESACES.md) | Dev container + optional Codespaces prebuilds |
| [docs/ops/MCP_SECURITY.md](docs/ops/MCP_SECURITY.md) | MCP / Copilot connectors policy for this repo |
| `scripts/build_collection.py` | Rebuild `docs/data/collection.json` from inventories |
| `.github/workflows/refresh-collection.yml` | Auto-refresh collection on inventory changes |
| `.github/workflows/pages.yml` | Optional Pages deploy via Actions |
| `.github/workflows/copilot-setup-steps.yml` | Python 3.12 for Copilot agent on Actions |
| `.devcontainer/devcontainer.json` | Codespaces / local dev container |

No credentials are included in this collection.

God First.
