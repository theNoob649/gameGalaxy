/* Hub: greeting chips, resume card, daily puzzle statuses + countdown,
   recently played, "new since last visit" dots, achievement ticker,
   hub music, and the Hacker secret. */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);
  const stats = G.stats();
  const today = G.dayKey();

  // ---- B: greeting chips ----
  function chips() {
    const total = G.totalSeconds();
    const played = Object.keys(stats.games).length;
    const show = G.LOGGED_IN || played > 0;
    const set = (k, v) => { const c = document.querySelector(`[data-chip="${k}"]`); if (c) { c.hidden = !show; c.querySelector("[data-v]").textContent = v; } };
    set("time", G.fmtDuration(total));
    set("ach", `${G.ach.count()} / ${G.ach.total}`);
    set("streak", String(G.currentStreak()));
    $("#first-visit-cta").hidden = show;
  }
  chips();
  document.addEventListener("gg:unlocked", chips);

  // ---- C: resume ----
  const RESUME = {
    "lockpick": (s) => s.currentLevel ? `You were at level ${s.currentLevel}.` : null,
    "twenty-forty-eight": (s) => s.score ? `Your board is waiting, score ${G.fmtNum(s.score)}.` : null,
    "coal-clicker": (s) => s.coal != null ? `${G.fmtNum(Math.floor(s.coal))} coal in the bank, and the miners kept digging.` : null,
    "daily-word": (s) => s.daily && s.daily.day === today && !s.daily.done && s.daily.guesses && s.daily.guesses.length ? `Daily word: guess ${s.daily.guesses.length + 1} of 6.` : null,
    "tower-defense": (s) => s.totalEnemiesKilled ? `${G.fmtNum(s.totalEnemiesKilled)} enemies defeated so far.` : null,
  };
  function resume() {
    const box = $("#resume");
    if (!box) return;
    const log = (stats.log || []).slice().reverse();
    const dismissed = G.store.get("gg:hub:resume-x", "");
    for (const entry of log) {
      const g = G.BY_SLUG[entry.g];
      if (!g || !g.playable || !g.tracked) continue;
      const save = G.readSave(g.dir);
      if (save == null) continue;
      const key = g.slug + ":" + entry.t;
      if (dismissed === key) return;
      if (Date.now() - entry.t > 14 * 86400000) return;
      let detail = null;
      try { detail = RESUME[g.slug] ? RESUME[g.slug](save) : null; } catch (e) { detail = null; }
      if (!detail) detail = g.cat === "cozy" ? "Your world is saved exactly as you left it." : `Last played ${G.timeAgo(entry.t)}. Your progress is saved.`;
      $("#resume-img").src = g.thumb;
      $("#resume-title").textContent = g.title;
      $("#resume-detail").textContent = detail;
      $("#resume-go").href = "/fun/" + g.slug;
      box.querySelector(".resume-card").style.setProperty("--glow", g.color + "66");
      box.hidden = false;
      $("#resume-x").onclick = () => { G.store.set("gg:hub:resume-x", key); box.hidden = true; };
      return;
    }
  }
  resume();

  // ---- D: daily puzzles ----
  const yesterday = G.addDays(today, -1);
  // A streak only counts if its last day was today or yesterday.
  const live = (n, last) => (last === today || last === yesterday ? n || 0 : 0);
  function dailyStatus(slug, save) {
    if (!save) return { text: "Not played today" };
    if (slug === "word-wheel") save = Object.assign({}, save, { streak: live(save.streak, save.lastDay) });
    if (slug === "daily-chain") save = Object.assign({}, save, { streak: live(save.streak, save.lastWonDay) });
    if (slug === "daily-word") {
      const d = save.daily || {};
      if (d.day !== today || !d.guesses || !d.guesses.length) return { text: "Not played today", streak: d.streak };
      if (!d.done) return { text: `In progress: ${d.guesses.length}/6`, streak: d.streak };
      const won = d.guesses[d.guesses.length - 1] === d.answer;
      return won ? { text: `Solved in ${d.guesses.length}/6`, solved: true, streak: d.streak } : { text: "Missed today", streak: 0 };
    }
    if (slug === "word-wheel") {
      const d = save.daily || {};
      if (d.day !== today || !d.found || !d.found.length) return { text: "Not played today", streak: save.streak };
      return { text: `${d.found.length} words · ${d.rank || ""}`.trim(), solved: d.rank === "Galactic", streak: save.streak, letters: d.letters };
    }
    if (slug === "daily-chain") {
      const d = save.daily || {};
      if (d.day !== today || (!d.solved || !d.solved.length) && !d.mistakes) return { text: "Not played today", streak: save.streak };
      if (d.done) return d.won ? { text: `Solved, ${d.mistakes} mistake${d.mistakes === 1 ? "" : "s"}`, solved: true, streak: save.streak } : { text: "Chain broken today", streak: 0 };
      return { text: `In progress: ${d.solved.length}/4 groups`, streak: save.streak };
    }
    return { text: "Not played today" };
  }
  document.querySelectorAll("[data-daily]").forEach((card) => {
    const st = dailyStatus(card.dataset.daily, G.readSave(card.dataset.dir));
    const el = card.querySelector("[data-status]");
    el.classList.toggle("solved", !!st.solved);
    el.innerHTML = `<span>${G.esc(st.text)}</span>` + (st.streak ? `<span class="streak">${G.icon("flame")}${st.streak}</span>` : "");
    if (st.letters && st.letters.length === 7) {
      const spans = card.querySelectorAll(".pv-wheel span");
      st.letters.slice(1).forEach((l, i) => { if (spans[i]) spans[i].textContent = l.toUpperCase(); });
      if (spans[6]) spans[6].textContent = st.letters[0].toUpperCase();
    }
  });
  const cd = $("#daily-countdown");
  function countdown() {
    const now = new Date();
    const mid = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
    const s = Math.max(0, Math.floor((mid - now) / 1000));
    cd.textContent = `in ${Math.floor(s / 3600)}h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}m`;
    if (G.dayKey() !== today) location.reload();
  }
  if (cd) { countdown(); setInterval(countdown, 30000); }

  // ---- F: recently played ----
  const recent = [];
  (stats.log || []).slice().reverse().forEach((e) => { if (!recent.includes(e.g) && G.BY_SLUG[e.g]) recent.push(e.g); });
  if (!recent.length) {
    Object.keys(stats.games).sort((a, b) => (stats.games[b].last || 0) - (stats.games[a].last || 0)).forEach((s) => { if (G.BY_SLUG[s]) recent.push(s); });
  }
  if (recent.length) {
    const track = $("#recent-track");
    track.innerHTML = recent.slice(0, 12).map((slug) => {
      const g = G.BY_SLUG[slug];
      return `<a class="game-card recent" href="/fun/${g.slug}" style="--c:${g.color}"><div class="thumb"><img src="${g.thumb}" alt="" loading="lazy"></div><div class="body"><div class="title">${G.esc(g.title)}</div></div></a>`;
    }).join("");
    $("#recent").hidden = false;
    const row = $("#recent .scroll-row");
    if (row && row._update) row._update();
  }

  // ---- "new since last visit" dots ----
  const lastCount = G.store.get("gg:hub:lastCount", null);
  if (lastCount != null && lastCount < G.GAMES.length) {
    G.GAMES.filter((g) => g.i >= lastCount).forEach((g) => {
      document.querySelectorAll(`.game-card[data-slug="${g.slug}"] .thumb`).forEach((t) => {
        const d = document.createElement("span"); d.className = "new-dot"; d.title = "New since your last visit"; t.appendChild(d);
      });
    });
  }
  G.store.set("gg:hub:lastCount", G.GAMES.length);
  if (G.LOGGED_IN) G.api("POST", "/api/hub-view", {}, { quiet: true });

  // ---- H: achievement ticker ("you're close") ----
  function ticker() {
    const track = $("#ticker-track");
    if (!track) return;
    const un = G.ach.all();
    const items = [];
    G.ach.defs.forEach((a) => {
      if (un[a.id] || a.secret || a.rule.t === "custom") return;
      const slug = a.game;
      const g = slug && G.BY_SLUG[slug];
      if (slug && (!g || !G.stats().games[slug])) return;
      const ctx = slug ? G.ach.ctxFor(slug) : {};
      const p = G.ach.progress(a.rule, ctx);
      if (!p || !(p.need > 0) || p.cur <= 0 || p.cur >= p.need) return;
      const ratio = p.cur / p.need;
      if (ratio < 0.3) return;
      const left = p.need - p.cur;
      const amount = p.time ? G.fmtDuration(left) : G.fmtNum(Math.ceil(left));
      const where = g ? ` in ${g.title}` : "";
      items.push({ ratio, href: g ? "/fun/" + g.slug : "/profile", html: `You're <strong>${G.esc(amount)}</strong> away from ${G.esc(a.name)}${G.esc(where)}` });
    });
    items.sort((a, b) => b.ratio - a.ratio);
    let list = items.slice(0, 5);
    if (list.length < 3) {
      const starters = ["memory-match", "snake", "daily-word", "lockpick", "coal-clicker", "twenty-forty-eight", "flap"]
        .filter((s) => !G.ach.has(s + ".first-play")).slice(0, 5 - list.length);
      list = list.concat(starters.map((s) => ({ href: "/fun/" + s, html: `Start a game of <strong>${G.esc(G.BY_SLUG[s].title)}</strong> to earn Insert Coin` })));
    }
    if (!list.length) list = [{ href: "/profile", html: "You've unlocked everything nearby. See your full list on your profile." }];
    const one = list.map((i) => `<a href="${i.href}">${G.icon("flame")}<span>${i.html}</span></a>`).join("");
    track.innerHTML = one + `<span aria-hidden="true" style="display:contents">${one.replace(/<a /g, '<a tabindex="-1" ')}</span>`;
    track.style.setProperty("--dur", Math.max(20, list.length * 9) + "s");
  }
  ticker();

  // ---- Hub music (after first interaction, if enabled) ----
  const startMusic = () => { G.audio.startMusic(); };
  ["pointerdown", "keydown"].forEach((ev) => window.addEventListener(ev, startMusic, { once: true }));
  document.addEventListener("gg:settings", () => {
    if (!G.settings().music || G.settings().muted) G.audio.stopMusic(); else G.audio.startMusic();
  });
  window.addEventListener("pagehide", () => G.audio.stopMusic());

  // ---- Secret: Hacker ----
  const css = "font-family:monospace;font-size:13px;color:#39FF14;background:#0B0F1E;padding:6px 10px;";
  console.log("%c> GAME GALAXY TERMINAL v1.0\n> Curious, are we? Type gg.hack() and press Enter.", css);
  window.gg = {
    hack() {
      const got = G.ach.unlock("secret.hacker");
      return got ? "ACCESS GRANTED. Achievement unlocked: Hacker." : "You've already hacked the mainframe.";
    },
  };
})();
