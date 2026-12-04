/* All Games: category chips, live search, sort, grid/list view, card
   badges (NEW / RESUME / complete), empty state with suggestions, and the
   "Lost in Space" and "The 42" secrets. */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);
  const grid = $("#games-grid");
  const cards = Array.from(grid.querySelectorAll(".game-card"));
  const search = $("#search"), sort = $("#sort"), bar = $("#filter-bar");
  const params = new URLSearchParams(location.search);
  let cat = params.get("cat") || "all";
  let q = params.get("q") || "";
  const stats = G.stats();
  const anyPlayed = Object.keys(stats.games).length > 0;

  // ---- badges ----
  cards.forEach((c) => {
    const slug = c.dataset.slug, g = G.BY_SLUG[slug];
    if (!g) return;
    const thumb = c.querySelector(".thumb");
    if (anyPlayed && g.tracked && !stats.games[slug]) {
      const r = document.createElement("span"); r.className = "ribbon-new"; r.textContent = "NEW"; thumb.appendChild(r);
    }
    if (g.tracked && G.readSave(g.dir) != null && stats.games[slug]) {
      const b = document.createElement("span"); b.className = "badge warm resume-badge"; b.textContent = "RESUME"; thumb.appendChild(b);
    }
    const defs = G.ach.forGame(slug);
    if (defs.length && defs.every((a) => G.ach.has(a.id))) c.classList.add("complete");
  });

  // ---- filtering ----
  function norm(s) { return s.toLowerCase().replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim(); }
  function matches(c, query) {
    if (!query) return true;
    const hay = norm(c.dataset.title + " " + c.dataset.blurb + " " + c.dataset.cat);
    return norm(query).split(" ").every((w) => hay.includes(w));
  }
  function score(c, query) {
    // Fuzzy closeness for "did you mean" suggestions.
    const a = norm(query), b = norm(c.dataset.title);
    if (!a) return 0;
    let s = 0;
    for (let n = Math.min(4, a.length); n >= 2; n--) {
      for (let i = 0; i + n <= a.length; i++) if (b.includes(a.slice(i, i + n))) s += n;
    }
    if (b[0] === a[0]) s += 2;
    return s;
  }
  const sorters = {
    rec: (a, b) => a.dataset.rec - b.dataset.rec,
    az: (a, b) => a.dataset.title.localeCompare(b.dataset.title),
    new: (a, b) => b.dataset.i - a.dataset.i,
    played: (a, b) => {
      const sa = stats.games[a.dataset.slug] || {}, sb = stats.games[b.dataset.slug] || {};
      return (sb.seconds || 0) - (sa.seconds || 0) || (sb.plays || 0) - (sa.plays || 0) || a.dataset.rec - b.dataset.rec;
    },
    hard: (a, b) => b.dataset.diff - a.dataset.diff || a.dataset.rec - b.dataset.rec,
  };
  function apply() {
    const order = cards.slice().sort(sorters[sort.value] || sorters.rec);
    let shown = 0;
    order.forEach((c) => {
      const ok = (cat === "all" || c.dataset.cat === cat) && matches(c, q);
      c.hidden = !ok;
      if (ok) shown++;
      grid.appendChild(c);
    });
    document.querySelectorAll(".cat-chip").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cat === cat)));
    const empty = $("#empty");
    empty.hidden = shown > 0;
    if (!shown) {
      $("#empty-title").textContent = q ? `No games match "${q}".` : "Nothing here yet.";
      $("#empty-sub").textContent = q ? "Try a different search? These are close:" : "";
      const sug = q ? cards.slice().sort((a, b) => score(b, q) - score(a, q)).slice(0, 3) : [];
      $("#suggest").innerHTML = sug.map((c) => `<a class="btn btn-secondary btn-sm" href="/fun/${c.dataset.slug}">${G.esc(c.querySelector(".title").textContent)}</a>`).join("");
    }
    const u = new URL(location.href);
    cat === "all" ? u.searchParams.delete("cat") : u.searchParams.set("cat", cat);
    q ? u.searchParams.set("q", q) : u.searchParams.delete("q");
    history.replaceState(null, "", u);
    checkLost();
  }
  document.querySelectorAll(".cat-chip").forEach((b) => b.addEventListener("click", () => { cat = b.dataset.cat; apply(); }));
  search.value = q;
  search.addEventListener("input", () => { q = search.value.trim(); apply(); });
  search.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { search.value = ""; q = ""; apply(); search.blur(); }
    if (e.key === "Enter") { const first = cards.find((c) => !c.hidden); if (first) first.click(); }
  });
  sort.value = G.store.get("gg:games:sort", "rec");
  sort.addEventListener("change", () => { G.store.set("gg:games:sort", sort.value); apply(); });

  // ---- grid / list ----
  function setView(v) {
    grid.classList.toggle("list", v === "list");
    document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === v)));
    G.store.set("gg:games:view", v);
  }
  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
  setView(G.store.get("gg:games:view", "grid"));

  // ---- mobile filter sheet ----
  const sheetBtn = $("#sheet-btn");
  sheetBtn.addEventListener("click", () => {
    const open = !bar.classList.contains("sheet-open");
    bar.classList.toggle("sheet-open", open);
    sheetBtn.setAttribute("aria-expanded", String(open));
    sheetBtn.innerHTML = open ? G.icon("check") + "DONE" : G.icon("sort") + "FILTER &middot; SORT";
  });

  // ---- Secret: Lost in Space (bottom of the full, unfiltered list) ----
  const marker = $("#lost-marker");
  function checkLost() {
    if (!marker || G.ach.has("secret.lost-in-space")) return;
    if (cat !== "all" || q) return;
    const r = marker.getBoundingClientRect();
    if (r.top < window.innerHeight && window.scrollY > 200) G.ach.unlock("secret.lost-in-space");
  }
  window.addEventListener("scroll", G.debounce(checkLost, 150), { passive: true });

  apply();

  // ---- Secret: The 42 (every card seen in one visit) ----
  if ("IntersectionObserver" in window && !G.ach.has("secret.the-42")) {
    const seen = new Set(JSON.parse(sessionStorage.getItem("gg:seen42") || "[]"));
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting && en.intersectionRatio >= 0.6) { seen.add(en.target.dataset.slug); io.unobserve(en.target); }
      });
      sessionStorage.setItem("gg:seen42", JSON.stringify(Array.from(seen)));
      if (seen.size >= cards.length) { G.ach.unlock("secret.the-42"); io.disconnect(); }
    }, { threshold: [0.6] });
    cards.forEach((c) => { if (!seen.has(c.dataset.slug)) io.observe(c); });
  }
})();
