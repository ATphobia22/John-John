# John-John GitHub App — design (security-first)

**Status:** Design only. Do not create the App until you need write automation beyond Actions.
**Principle:** Prefer GitHub Actions + `GITHUB_TOKEN` first. Use a GitHub App only when you need installation-scoped access across multiple repos or scheduled public metadata sync without a PAT.

## When you need an App vs Actions

| Need | Prefer |
|------|--------|
| Rebuild `collection.json` on inventory change | Actions (`refresh-collection.yml`) |
| Publish `docs/` as Pages | Actions (`pages.yml`) or branch `/docs` |
| Read public repo metadata for ATphobia22 | Actions + public API (no auth) or App with `metadata: read` |
| Comment on PRs that touch inventories | App or Actions `pull-requests: write` |
| Long-lived bot across private repos | **Avoid** — private contents stay out of John-John |

## Recommended App identity

- **Name:** `John-John Inventory Bot` (or `jj-inventory`)
- **Homepage:** `https://atphobia22.github.io/John-John/`
- **Webhook URL:** only if you handle events; otherwise disable webhooks until needed
- **Webhook secret:** random 32+ bytes in GitHub Secrets, never in git

## Permissions (least privilege)

### Repository permissions

| Permission | Access | Why |
|------------|--------|-----|
| Metadata | Read-only | Always required |
| Contents | Read and write | Update `docs/data/collection.json` only |
| Pull requests | Read and write | Optional: open/update inventory PRs |
| Issues | No access | Not needed |
| Administration | No access | Never |

### Account permissions

None required for single-user install on `ATphobia22/John-John`.

### Install target

- Only **`ATphobia22/John-John`** (not all repositories)
- Do **not** grant access to private family/business repos

## Token model

- Use **installation access tokens** (~1 hour), never store a PAT in the repo
- Rotate client secret if leaked; revoke installations immediately
- Never log tokens; never commit `.pem` private key

## Allowed operations (allow-list)

1. Read `inventories/*.txt` / `*.md`
2. Run `scripts/build_collection.py` (or equivalent)
3. Commit **only** `docs/data/collection.json` (or open a PR with that single file)
4. Optional: post a PR comment if inventory line fails a public-repo HEAD check

## Forbidden operations

- Read or copy private repository contents into John-John
- Store credentials, API keys, or Drive tokens
- Broad `contents: write` on all repos
- OAuth user-to-server flow for this bot (prefer App installation)

## Implementation sketch

```text
Event: push to inventories/* OR schedule (weekly)
  → create installation token
  → checkout John-John
  → python scripts/build_collection.py
  → if diff: commit or open PR
  → (optional) GET https://api.github.com/repos/ATphobia22/{public_name}
       for public names only; never fetch private blobs
```

## Secrets (GitHub → Settings → Secrets)

| Secret | Purpose |
|--------|---------|
| `JJ_APP_ID` | App ID |
| `JJ_APP_PRIVATE_KEY` | PEM private key |
| Webhook secret (if used) | Validate payloads |

Store these only as GitHub Actions secrets or your password manager—not in Drive inventories and not in this repo.

## Rollout order

1. Finish Pages with **Deploy from a branch → main → /docs** (or enable Actions Pages source)
2. Ship `refresh-collection.yml` (no App)
3. If you later need multi-repo or signed bot identity, create the App with the matrix above
4. Install on **John-John only**, test dry-run PR, then allow direct commit

## QA checklist

- [ ] App installed on one repo only
- [ ] Permissions match table (screenshot Settings → Permissions)
- [ ] Private repos appear in UI as name-only, no links
- [ ] Bot commit touches only `docs/data/collection.json`
- [ ] No secrets in git history (`git log -p` / secret scanning)

God First.
