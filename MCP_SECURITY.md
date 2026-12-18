# MCP security policy (John-John)

Applies to repository MCP settings for Copilot cloud agent, Automations, and code review.
Official overview: repository Settings → Copilot → MCP servers.

## Defaults

- Leave **built-in GitHub MCP** (current-repo scoped) and **Playwright** as GitHub provides them
- Do **not** add a custom `github-mcp-server` JSON block or widen toolsets with PATs/Apps unless there is a documented need
- Prefer **Copilot connectors** (sign-in) over hand-rolled MCP JSON when a verified service is enough
- Connectors work in cloud **sandbox** sessions; they are **not** supported on sessions that run on **GitHub Actions**

## Hard rules

1. **No secrets in git** — no PATs, App private keys, or API tokens in this repo or inventories
2. **Agents secrets only** — names must be prefixed `COPILOT_MCP_` if an MCP server needs credentials
3. **Allowlist tools** — avoid `tools: ["*"]` on servers that can write or reach private data
4. **Annotations are hints** — `readOnlyHint` is not enforcement; still prefer read-only tools
5. **Code review** — Copilot code review only uses tools with `annotations.readOnlyHint: true`
6. **Private data** — private repos stay name-only in inventories; MCP must not pull private blobs into John-John
7. **Inventory writes** — regenerate `docs/data/collection.json` via `scripts/build_collection.py` and `.github/workflows/refresh-collection.yml`, not autonomous MCP write tools

## Tool annotations (MCP spec)

| Annotation | Meaning |
|------------|---------|
| `readOnlyHint` | Does not modify environment (default false) |
| `destructiveHint` | May delete/overwrite when not read-only |
| `idempotentHint` | Repeat same args has no extra effect |
| `openWorldHint` | Interacts with open external world |

Treat annotations from untrusted servers as untrusted.

## Optional: disable MCP for code review

Settings → Copilot → Code review → turn off **Allow Copilot to use MCP tools when reviewing pull requests** if tools should be cloud-agent only.

## Actions agent environment

Sessions that run on GitHub Actions can use `.github/workflows/copilot-setup-steps.yml` to install Python (and only other deps you add). Do not put secrets in that workflow file.

## Validation

- Assign an issue to Copilot or request a review; open the session log → **Start MCP Servers**
- Confirm only expected tools appear

God First.
