/* Your profile: lifetime stats, achievements (site / per game / secret),
   per-game stats, recent plays, cloud saves. Works for guests (this
   device) and logged-in players (merged with the server). */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);
  const stats = G.stats();
  const un = G.ach.all();

  if (G.store.get("gg:welcome", false)) {
    G.store.del("gg:welcome");
    setTimeout(() => G.toast({ type: "success", title: "WELCOME TO GAME GALAXY", msg: "Your account is ready. Saves on this device are being backed up now.", icon: "rocket", timeout: 6000 }), 400);
  }

  // ---- header chips ----
  const total = G.totalSeconds();
  $("#h-time").textContent = G.fmtDuration(total);
  $("#h-ach").textContent = `${G.ach.count()} / ${G.ach.total}`;
  $("#h-streak").textContent = `${G.currentStreak()}-DAY STREAK`;
  const copy = $("#copy-link");
  if (copy) copy.addEventListener("click", async () => {
    const url = location.origin + copy.dataset.url;
    try { await navigator.clipboard.writeText(url); G.toast({ type: "success", title: "LINK COPIED", msg: url, icon: "check" }); }
    catch (e) { G.toast({ type: "info", title: "YOUR PUBLIC LINK", msg: url, icon: "external" }); }
  });

  // ---- lifetime stats ----
  const games = stats.games;
  const slugs = Object.keys(games).filter((s) => G.BY_SLUG[s]);
  const fav = slugs.slice().sort((a, b) => (games[b].seconds || 0) - (games[a].seconds || 0))[0];
  const cards = [
    ["clock", G.fmtDuration(total), "Total playtime"],
    ["joystick", slugs.length, "Games played"],
    ["play", stats.sessions || 0, "Game sessions"],
    ["bolt", G.fmtDuration(stats.longestSession || 0), "Longest session"],
    ["flame", G.currentStreak(), "Current streak"],
    ["calendar", Math.max(stats.longestStreak || 0, G.currentStreak()), "Longest streak"],
    ["heart", fav ? G.BY_SLUG[fav].title : "-", "Favorite game", true],
    ["trophy", G.ach.count(), `Achievements of ${G.ach.total}`],
  ];
  $("#stat-cards").innerHTML = cards.map(([ic, n, l, small]) =>
    `<div class="card stat-card ${small ? "small" : ""}">${G.icon(ic)}<div class="n">${G.esc(n)}</div><div class="l">${G.esc(l)}</div></div>`).join("");

  // ---- achievements ----
  const fmtDate = (ts) => new Date(ts).toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }).toUpperCase();
  function achItem(a, ctx) {
    const got = un[a.id];
    let bar = "";
    if (!got && ctx) {
      const p = G.ach.progress(a.rule, ctx);
      if (p && p.need > 0) {
        const pct = Math.min(100, Math.round((p.cur / p.need) * 100));
        bar = `<div class="bar"><i style="width:${pct}%"></i></div><div class="dt">${p.time ? G.fmtDuration(p.cur) + " / " + G.fmtDuration(p.need) : G.fmtNum(p.cur) + " / " + G.fmtNum(p.need)}</div>`;
      }
    }
    return `<li class="ach ${got ? "" : "locked"}"><span class="ic">${G.icon(got ? a.icon || "trophy" : "lock")}</span><div>
      <div class="nm">${G.esc(a.name)}</div><div class="ds">${G.esc(a.desc)}</div>${got ? `<div class="dt">UNLOCKED ${fmtDate(got)}</div>` : bar}</div></li>`;
  }
  const site = G.ach.defs.filter((a) => a.kind === "site");
  const secret = G.ach.defs.filter((a) => a.kind === "secret");
  $("#site-list").innerHTML = site.map((a) => achItem(a, {})).join("");
  $("#site-count").textContent = `${site.filter((a) => un[a.id]).length} / ${site.length}`;
  const secretGot = secret.filter((a) => un[a.id]);
  $("#secret-list").innerHTML = secretGot.map((a) => achItem(a)).join("") +
    `<li class="ach locked secret"><span class="ic">${G.icon("lock")}</span><div><div class="nm">??? (${secretGot.length} of ${secret.length} discovered)</div><div class="ds">Secret achievements reveal themselves when you find them.</div></div></li>`;
  $("#secret-count").textContent = `${secretGot.length} / ${secret.length}`;

  let gameEarned = 0, gameTotal = 0;
  const groups = G.GAMES.filter((g) => g.tracked).map((g) => {
    const defs = G.ach.forGame(g.slug);
    const got = defs.filter((a) => un[a.id]).length;
    gameEarned += got; gameTotal += defs.length;
    return { g, defs, got };
  }).sort((a, b) => b.got / b.defs.length - a.got / a.defs.length || a.g.rec - b.g.rec);
  $("#game-groups").innerHTML = groups.map(({ g, defs, got }) => {
    const ctx = G.ach.ctxFor(g.slug);
    const items = defs.map((a) => (!un[a.id] && a.secret)
      ? `<li class="ach locked secret"><span class="ic">${G.icon("lock")}</span><div><div class="nm">???</div><div class="ds">Secret achievement</div></div></li>`
      : achItem(a, ctx)).join("");
    return `<details class="game-group"><summary><img src="${g.thumb}" alt="" loading="lazy"><span class="gname">${G.esc(g.title)}</span>
      <span class="progress" aria-hidden="true"><i style="width:${Math.round((got / defs.length) * 100)}%"></i></span><span class="gcount">${got} / ${defs.length}</span></summary>
      <ul class="ach-list">${items}</ul></details>`;
  }).join("");
  $("#game-count").textContent = `${gameEarned} / ${gameTotal}`;
  $("#ach-total").textContent = `${G.ach.count()} / ${G.ach.total}`;
  if (!G.ach.count()) {
    const starters = ["memory-match", "snake", "daily-word"].map((s) => G.BY_SLUG[s]);
    const e = $("#ach-empty");
    e.hidden = false;
    e.innerHTML = `<p style="margin:0 0 12px">Play games to earn achievements! Here are some to start with:</p>
      <div style="display:flex;gap:10px;flex-wrap:wrap">${starters.map((g) => `<a class="btn btn-secondary btn-sm" href="/fun/${g.slug}">${G.icon("trophy")}Insert Coin: ${G.esc(g.title)}</a>`).join("")}</div>`;
  }

  // ---- per-game stats ----
  const rows = slugs.sort((a, b) => (games[b].last || 0) - (games[a].last || 0)).map((s) => {
    const g = G.BY_SLUG[s], st = games[s];
    const save = g.tracked ? G.readSave(g.dir) : null;
    let best = "-";
    if (g.hud && g.hud[0] && save) { const v = G.ach.getPath(save, g.hud[0][1]); if (typeof v === "number") best = `${G.fmtNum(v)} <span class="faint">${G.esc(g.hud[0][0].toLowerCase())}</span>`; }
    const outcomes = (st.wins || 0) + (st.losses || 0);
    const rate = outcomes ? Math.round(((st.wins || 0) / outcomes) * 100) + "%" : "-";
    const defs = G.ach.forGame(s);
    return `<tr><td><a href="/fun/${s}">${G.esc(g.title)}</a></td><td class="num">${st.plays || 0}</td><td class="num">${G.fmtDuration(st.seconds || 0)}</td>
      <td class="num">${best}</td><td class="num">${rate}</td><td class="num">${defs.length ? defs.filter((a) => un[a.id]).length + " / " + defs.length : "-"}</td>
      <td class="num faint">${st.last ? G.esc(G.timeAgo(st.last)) : "-"}</td></tr>`;
  });
  $("#per-game").innerHTML = rows.length
    ? `<table class="per-game-table"><thead><tr><th>Game</th><th>Plays</th><th>Time</th><th>High score</th><th>Win rate</th><th>Achievements</th><th>Last played</th></tr></thead><tbody>${rows.join("")}</tbody></table>`
    : `<p class="muted" style="margin:0">No games played yet.</p>`;

  // ---- recent plays ----
  function renderTimeline(items) {
    const tl = $("#timeline");
    if (!items.length) {
      $("#recent-wrap").innerHTML = `<div class="empty-state" style="padding:24px">${G.icon("joystick")}<h3>START PLAYING TO SEE YOUR HISTORY!</h3><a class="btn btn-primary" href="/games">BROWSE GAMES</a></div>`;
      return;
    }
    tl.innerHTML = items.slice(0, 20).map((p) => {
      const g = G.BY_SLUG[p.game];
      if (!g) return "";
      const bits = [G.fmtDuration(p.dur)];
      if (p.score != null) bits.push("score " + G.fmtNum(p.score));
      if (p.outcome) bits.push(p.outcome === "win" ? "won" : "lost");
      return `<li><img src="${g.thumb}" alt="" loading="lazy"><div><div class="tname"><a href="/fun/${g.slug}">${G.esc(g.title)}</a></div><div class="tmeta">${G.esc(bits.join(" · "))}</div></div><span class="tago">${G.esc(G.timeAgo(p.at))}</span></li>`;
    }).join("");
  }
  const localRecent = (stats.log || []).slice().reverse().map((e) => ({ game: e.g, at: e.t, dur: e.d, outcome: e.o, score: null }));

  if (!G.LOGGED_IN) { renderTimeline(localRecent); return; }

  G.api("GET", "/api/profile/me").then((r) => {
    if (!r.ok) { renderTimeline(localRecent); return; }
    const server = (r.recent || []).map((p) => ({ game: p.game, at: p.started_at * 1000, dur: p.duration_sec, outcome: p.outcome, score: p.final_score }));
    renderTimeline(server.length ? server : localRecent);
    const cl = $("#cloud-list");
    if (!r.saves.length) { cl.innerHTML = '<li class="muted">No cloud saves yet. Play any game and it backs up automatically.</li>'; return; }
    cl.innerHTML = r.saves.map((s) => {
      const g = G.BY_DIR[s.game];
      return `<li data-game="${G.esc(s.game)}"><img src="${g ? g.thumb : ""}" alt="" loading="lazy"><div><div class="tname">${G.esc(g ? g.title : s.game)}</div>
        <div class="tmeta">Last synced ${G.esc(G.timeAgo(s.updated_at * 1000))} · ${(s.size / 1024).toFixed(1)} KB · v${s.version}</div></div>
        <button class="btn btn-ghost btn-sm" type="button" data-del="${G.esc(s.game)}">${G.icon("trash")}DELETE</button></li>`;
    }).join("");
    cl.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-del]");
      if (!b) return;
      const dir = b.dataset.del, g = G.BY_DIR[dir];
      const ok = await G.confirm("DELETE CLOUD SAVE?", `<p>Delete the cloud copy of <strong>${G.esc(g ? g.title : dir)}</strong>? The save on this device stays.</p>`, { danger: true, ok: "DELETE" });
      if (!ok) return;
      const res = await G.api("DELETE", `/api/saves/${encodeURIComponent(dir)}/auto`);
      if (res.ok) {
        G.store.del("gg:savemeta:" + dir);
        b.closest("li").remove();
        G.toast({ type: "success", title: "CLOUD SAVE DELETED", icon: "trash" });
      }
    });
  });
})();
