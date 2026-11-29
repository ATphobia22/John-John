# Enable GitHub Pages for John-John

Official docs: https://docs.github.com/en/pages

## Option A — Deploy from a branch (simplest)

1. Open https://github.com/ATphobia22/John-John/settings/pages
2. Under **Build and deployment → Source**, choose **Deploy from a branch**
3. Branch: **main**
4. Folder: **/docs**
5. Click **Save**
6. Wait 1–2 minutes; site URL: https://atphobia22.github.io/John-John/

`docs/.nojekyll` is present so Jekyll does not strip `assets/` or `data/`.

## Option B — GitHub Actions (workflow included)

1. Same Settings → Pages URL
2. Source: **GitHub Actions**
3. Ensure `.github/workflows/pages.yml` is on `main`
4. Actions tab → **Deploy GitHub Pages** → Run workflow (or push to `docs/**`)
5. Approve the **github-pages** environment on first run if prompted

## Verify

```bash
curl -sI https://atphobia22.github.io/John-John/ | head
curl -sI https://atphobia22.github.io/John-John/data/collection.json | head
```

Expect HTTP 200. If 404: Pages source not set, or build still running.

## Note on visibility

Public Pages require a public repository on GitHub Free. If the repo is private, either make it public or use a plan that allows private Pages.

God First.
