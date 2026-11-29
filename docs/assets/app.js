(async function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  let data;
  try {
    const res = await fetch("data/collection.json");
    data = await res.json();
  } catch (e) {
    console.error(e);
    $("#repo-grid").innerHTML = "<p class='muted'>Could not load collection data.</p>";
    return;
  }

  const { repos, goals, stats } = data;

  const statItems = [
    [stats.repos, "GitHub repos"],
    [stats.public, "Public"],
    [stats.private, "Private (name only)"],
    [stats.goals, "Tracked goals"],
    [stats.drive_items.toLocaleString(), "Drive items"],
    [stats.drive_gb + " GB", "Drive size"],
    [stats.local_files, "Local uploads"],
    [stats.local_gb + " GB", "Local size"],
  ];
  $("#stats").innerHTML = statItems
    .map(
      ([v, l]) =>
        `<div class="stat" role="listitem"><strong>${v}</strong><span>${l}</span></div>`
    )
    .join("");

  const allTags = [...new Set(repos.flatMap((r) => r.tags || []))].sort();
  const filters = $("#filters");
  filters.innerHTML =
    `<button type="button" class="chip" data-tag="all" aria-pressed="true">All</button>` +
    allTags
      .map(
        (t) =>
          `<button type="button" class="chip" data-tag="${t}" aria-pressed="false">${t}</button>`
      )
      .join("");

  let activeTag = "all";
  let query = "";

  function matches(repo) {
    if (activeTag !== "all" && !(repo.tags || []).includes(activeTag)) return false;
    if (!query) return true;
    const q = query.toLowerCase();
    const hay = [
      repo.name,
      repo.description || "",
      repo.language || "",
      ...(repo.tags || []),
      repo.private ? "private" : "public",
    ]
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  }

  function renderRepos() {
    const list = repos.filter(matches);
    const grid = $("#repo-grid");
    if (!list.length) {
      grid.innerHTML = `<p class="muted">No repos match.</p>`;
      return;
    }
    grid.innerHTML = list
      .map((r) => {
        const title = r.private
          ? `<h3>${escapeHtml(r.name)}</h3>`
          : `<h3><a href="${r.url}" target="_blank" rel="noopener">${escapeHtml(r.name)}</a></h3>`;
        const badge = r.private
          ? `<span class="badge private">private</span>`
          : `<span class="badge">public</span>`;
        const lang = r.language
          ? `<span class="badge lang">${escapeHtml(r.language)}</span>`
          : "";
        const tags = (r.tags || [])
          .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
          .join("");
        return `<article class="repo" data-name="${escapeHtml(r.name)}">
          ${title}
          <p class="desc">${escapeHtml(r.description || "No description.")}</p>
          <div class="meta">${badge}${lang}<span>upd ${escapeHtml(r.updated || "—")}</span></div>
          <div class="tags">${tags}</div>
        </article>`;
      })
      .join("");
  }

  function renderGoals() {
    const q = query.toLowerCase();
    const list = goals.filter((g) => !q || g.toLowerCase().includes(q));
    $("#goal-list").innerHTML = list.map((g) => `<li>${escapeHtml(g)}</li>`).join("") ||
      `<li class="muted">No goals match.</li>`;
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  filters.addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    activeTag = btn.dataset.tag;
    $$(".chip", filters).forEach((c) =>
      c.setAttribute("aria-pressed", c === btn ? "true" : "false")
    );
    renderRepos();
  });

  $("#q").addEventListener("input", (e) => {
    query = e.target.value.trim();
    renderRepos();
    renderGoals();
  });

  renderRepos();
  renderGoals();
})();
