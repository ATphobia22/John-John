# John-John — Anthony John Tucker (`ATphobia22`) Master Archive & Biography Portal

**Live Family-Safe GitHub Pages Portal:** [https://atphobia22.github.io/John-John/](https://atphobia22.github.io/John-John/)
**Uploaded Source Review (2026-12-18):** [Technical review](docs/research/uploaded-source-review-2026-12-18.md) · [Machine-readable inventory](docs/data/uploaded-source-review-2026-12-18.json)
**Location:** Mount Vernon, Posey County, Indiana `47620` | **Organization:** Tucker Inc.82
**Last Verified:** December 17, 2026 (Deploy GitHub Pages **#7** passed on `main`; PRs **#1, #3, #4, #5, #6** merged; `main` is the sole active branch)

This repository is the master collection and public-interest biography of everything Anthony John Tucker has researched, designed, architected, and built across code, geospatial digital twins, energy, clinical informatics, music, and community stewardship — with all credentials, tokens, account numbers, and sensitive items strictly redacted.

## Verified Totals (As of December 17, 2026)

| Category | Verified Count | Scope / Source |
|---|---:|---|
| **Original GitHub Repos** | **27** (`19` public + `8` private) | `1,164,239` lines / `7,648` files (`1,306` total repos incl. `1,279` forks) |
| **Live Deployments** | **7** GitHub Pages + **2** cloud apps | Plus `6` Pages-ready repos with root `index.html` |
| **NotebookLM Corpora (3 Accounts)** | **164** notebooks | **6,710** indexed sources · **278,456,679** total tokens *(shared items may overlap)* |
| **Google Drive Systems (Primary)** | **1,310+** chronological items | `2019-11-16` through `2026-12-12` (`2,670` items, `26.8 GB` total) |
| **Google Drive (`atphobia82@gmail.com`)** | **9** folders · **120+** files | `54` notebooks (`2,199` sources / `72.32M` tokens), `7` Keep notes, `1,626` Nov 2026 commits |
| **Google Drive (`tuckerinc82@gmail.com`)** | **69** folders · **29** code files | `51` notebooks (`2,097` sources / `115.05M` tokens), `142+` Docs, `85+` PDFs |
| **Tracked Goals** | **22** active goals | Listed in `inventories/goals-list.txt` |

### Multi-Account NotebookLM Rollup

| Google Account | Notebooks | Indexed Sources | Total Tokens | Inventory Record |
|---|---:|---:|---:|---|
| `atphobia22@gmail.com` | 59 | 2,414 | 91,085,970 | `inventories/notebooklm-notebooks.md` |
| `atphobia82@gmail.com` | 54 | 2,199 | 72,322,924 | `atphobia82-dossier-2026-12-17.md` |
| `tuckerinc82@gmail.com` | 51 | 2,097 | 115,047,785 | `tuckerinc82-inventory-2026-12-17.md` |
| **Combined (3 Audited Accounts)** | **164** | **6,710** | **278,456,679** | — |

## Biography in Code (2019–2026)

Read **[BIOGRAPHY-IN-CODE.md](BIOGRAPHY-IN-CODE.md)** — *Building 1.16 Million Lines Against the Odds (2019–2026)* — documenting how Anthony John Tucker served **2 1/4 years locked up** (without coding during that span) and built this ecosystem exclusively on **his mother's iPhone 11** with free software, no Wi-Fi, and no outside technical help, through **1 house fire**, **two flooded properties**, and losing **his mother and brother a month before release**, serving **3 states and 9 counties** along the **Ohio–Wabash Confluence**.

## Repository Structure

- `docs/` — GitHub Pages site (`index.html`, `.nojekyll`, `_config.yml`, `data/*.json` including the uploaded-source review dataset, `ops/MCP_SECURITY.md`, `research/` including the source-review report)
- `inventories/` — Account audits, Drive inventories (`drive-parts/`), GitHub LOC breakdown, NotebookLM, Keep, Gmail, and Eco-Valley FAQ
- `extracted-archives/` — Unzipped source archives (`tri-state-engineering-source/`, `tucker-console-16/`)
- `scripts/` — `build_collection.py` and `build_repo_manifest.py`
- `wrangle/` — Local-first Python ingestion, SQLite + TF-IDF hybrid search, clustering, and FastAPI service
- `ATphobia22.github.io-redirect/` — Drop-in root redirect `index.html` for a public `ATphobia22.github.io` repo
- `.github/workflows/` — `pages.yml`, `refresh-collection.yml`, `copilot-setup-steps.yml`

No credentials, API keys, or `ghp_` tokens are stored in this repository. God First.
