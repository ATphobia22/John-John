# Codespaces and prebuilds for John-John

Official docs: https://docs.github.com/en/codespaces/prebuilding-your-codespaces

## Dev container

`.devcontainer/devcontainer.json` provides Python 3.12 for:

- `scripts/build_collection.py`
- optional work under `wrangle/`

Static site files under `docs/` do not need a container.

## Create a codespace

1. Open https://github.com/ATphobia22/John-John
2. **Code** → **Codespaces** → **Create codespace on main**

## Optional prebuilds (Settings UI)

Prebuilds are configured in the repository UI, not only by committing files.

1. https://github.com/ATphobia22/John-John/settings/codespaces
2. **Prebuilds** → **Set up prebuild**
3. Branch: **main**
4. Configuration file: `.devcontainer/devcontainer.json`
5. Trigger: prefer **On configuration change** (or a schedule) over **Every push** so inventory-only commits do not rebuild images constantly
6. Choose region(s) you use
7. Save

Prebuilds use Actions minutes and storage. Skip them if you rarely open codespaces.

## Security

- Do not bake PATs, Drive credentials, or private repo contents into the prebuild
- Same rule as the collection: inventory metadata only; no secrets in git

God First.
