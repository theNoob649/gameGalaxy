/* Game page: loading sequence, cloud-save reconcile, session tracking,
   HUD, pause menu, tutorial, fullscreen, achievements sidebar. */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);
  const game = JSON.parse($("#game-data").textContent);
  const frame = $("#game-frame"), cabinet = $("#cabinet");
  const loading = $("#loading"), loadBar = $("#load-bar"), loadSub = $("#load-sub"), loadFail = $("#load-fail");
  const pauseEl = $("#pause"), tutEl = $("#tutorial"), fpsEl = $("#fps");
  const S = () => G.settings();

  let session = null, paused = false, tutorialOpen = false, loaded = false, leaving = false;
  let lastInput = 0, lastTick = 0, cloudTimer = null, startBest = null, recordShown = false;
  let failTimer = null, slowTimer = null;

  // ------------------------------------------------------------------
  // Messaging to the game frame
  // ------------------------------------------------------------------
  function toFrame(msg) {
    try { frame.contentWindow.postMessage(Object.assign({ source: "gg-host" }, msg), location.origin); } catch (e) { /* ignore */ }
  }

  // ------------------------------------------------------------------
  // Loading sequence
  // ------------------------------------------------------------------
  function setProgress(p) {
    const n = Math.max(0, Math.min(8, Math.round(p / 12.5)));
    loadBar.innerHTML = `LOADING <span class="fill">${"█".repeat(n)}</span><span>${"░".repeat(8 - n)}</span> ${p}%`;
  }
  function fail() {
    clearTimeout(slowTimer);
    loading.hidden = false;
    loadSub.hidden = true;
    loadBar.hidden = true;
    $(".insert-coin").classList.remove("blink");
    $(".insert-coin").textContent = "TILT";
    loadFail.hidden = false;
  }
  async function launch() {
    if (!game.playable) { loading.hidden = true; return; }
    loadFail.hidden = true; loadBar.hidden = false; loading.hidden = false;
    $(".insert-coin").textContent = "INSERT COIN";
    $(".insert-coin").classList.add("blink");
    setProgress(12);
    slowTimer = setTimeout(() => { loadSub.hidden = false; }, 3000);
    failTimer = setTimeout(fail, 20000);
    let decision = "local";
    if (game.tracked) decision = await G.cloud.reconcile(game.dir, game.title);
    if (decision === "cancel") { leave("/"); return; }
    setProgress(50);
    const minShow = new Promise((r) => setTimeout(r, 650));
    frame.onload = async () => {
      clearTimeout(failTimer);
      if (!game.external) {
        let bad = false;
        try { const d = frame.contentDocument; bad = !d || !!d.querySelector(".error-page"); } catch (e) { bad = false; }
        if (bad) { fail(); return; }
      }
      setProgress(100);
      await minShow;
      clearTimeout(slowTimer);
      loading.hidden = true;
      frame.classList.add("ready");
      onFrameLoaded();
    };
    frame.src = game.src;
  }
  $("#load-retry").addEventListener("click", () => { frame.removeAttribute("src"); launch(); });

  function onFrameLoaded() {
    loaded = true;
    paused = false;
    pauseEl.hidden = true;
    if (session) G.endSession(session);
    session = G.startSession(game.slug);
    startBest = hudValue(0);
    recordShown = false;
    lastTick = Date.now();
    lastInput = Date.now();
    hookFrameInput();
    if (S().fps) { fpsEl.hidden = false; toFrame({ type: "fps", on: true }); }
    toFrame({ type: "volume" });
    renderHud();
    renderStats();
    try { frame.focus(); frame.contentWindow.focus(); } catch (e) { /* ignore */ }
    maybeAutoTutorial();
  }
  function hookFrameInput() {
    if (game.external) return;
    try {
      const w = frame.contentWindow;
      const mark = () => { lastInput = Date.now(); };
      ["keydown", "pointerdown", "touchstart", "wheel"].forEach((ev) => w.addEventListener(ev, mark, { passive: true, capture: true }));
      // "?" and "f" from inside the game, unless the game is typing-based.
      w.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && document.querySelector(".modal-backdrop")) e.preventDefault();
      }, true);
    } catch (e) { /* ignore */ }
  }

  // ------------------------------------------------------------------
  // Session ticking (play time), autosave flush, live achievements
  // ------------------------------------------------------------------
  setInterval(() => {
    const now = Date.now();
    const dt = Math.min(5, (now - lastTick) / 1000);
    lastTick = now;
    if (!session || !loaded) return;
    const countHidden = game.slug === "coal-clicker"; // idle game: running in the background counts
    if (paused || tutorialOpen || (document.hidden && !countHidden)) return;
    G.tickSession(session, dt);
    if (Math.floor(session.seconds) % 15 === 0) { G.saveStats(); renderStats(); G.ach.checkGame(game.slug); }
    if (Math.floor(session.seconds) % 5 === 0) G.ach.checkSite({ live: true });
  }, 1000);

  function flush(keepalive) {
    if (session) { G.endSession(session, keepalive); }
    if (G.LOGGED_IN && game.tracked && G.cloud.meta(game.dir).dirty) G.cloud.push(game.dir, { keepalive: true, silent: true });
  }
  window.addEventListener("pagehide", () => flush(true));
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      G.saveStats();
      if (G.LOGGED_IN && game.tracked && G.cloud.meta(game.dir).dirty) G.cloud.push(game.dir, { silent: true });
    }
  });

  // ------------------------------------------------------------------
  // HUD
  // ------------------------------------------------------------------
  let lastSave = null;
  function currentSave() {
    if (lastSave === null) lastSave = G.readSave(game.dir);
    return lastSave;
  }
  function hudValue(i) {
    const h = game.hud[i];
    if (!h) return null;
    const v = G.ach.getPath(currentSave() || {}, h[1]);
    return typeof v === "number" ? v : null;
  }
  function renderHud() {
    const save = currentSave() || {};
    document.querySelectorAll("[data-hud]").forEach((el) => {
      const v = G.ach.getPath(save, el.dataset.hud);
      const text = v == null ? "-" : typeof v === "number" ? G.fmtNum(v) : String(v);
      if (el.textContent !== text) {
        el.textContent = text;
        if (!document.documentElement.dataset.motion || document.documentElement.dataset.motion !== "reduced") {
          el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump");
        }
      }
    });
  }
  function checkRecord() {
    const label = game.hud[0] && game.hud[0][0];
    if (!label || !/BEST|HIGH/.test(label) || recordShown) return;
    const v = hudValue(0);
    if (v == null || startBest == null || startBest <= 0) return;
    const lowerIsBetter = /EASY|MED|HARD|TIME|ms/.test(label);
    if (lowerIsBetter ? v < startBest : v > startBest) {
      recordShown = true;
      const el = document.querySelector("[data-hud]");
      if (el) el.classList.add("record");
      G.audio.play("highscore");
      const t = G.toast({ type: "achievement", kicker: game.title, title: "NEW HIGH SCORE!", msg: `${label}: ${G.fmtNum(v)}`, icon: "star", timeout: 4000 });
      if (t) G.sparkle(t.el);
    }
  }

  // ------------------------------------------------------------------
  // Messages from the game
  // ------------------------------------------------------------------
  window.addEventListener("message", (ev) => {
    if (ev.origin !== location.origin || ev.source !== frame.contentWindow) return;
    const m = ev.data;
    if (!m || m.source !== "gg") return;
    switch (m.type) {
      case "save": onSave(m.slug, m.payload); break;
      case "win": onOutcome("win"); break;
      case "lose": onOutcome("lose"); break;
      case "unlock": G.ach.unlockCustom(game.slug, m.key); break;
      case "secret":
        if (m.id === "konami") G.ach.unlock("secret.konami");
        if (m.id === "gg") G.ach.unlock("secret.gg");
        break;
      case "key": if (m.key === "Escape" && !game.ownTutorial) togglePause(); break;
      case "nav": leave(m.to || "/"); break;
      case "fps": fpsEl.textContent = m.fps + " FPS"; break;
      case "click": G.audio.play("click"); break;
      case "load": toFrame({ type: "load-result", requestId: m.requestId, payload: G.readSave(m.slug) }); break;
    }
  });

  function onSave(slug, payload) {
    if (slug !== game.dir) return;
    try { lastSave = JSON.parse(payload); } catch (e) { lastSave = payload; }
    lastInput = Date.now();
    renderHud();
    checkRecord();
    const sc = hudValue(0);
    if (session && sc != null) session.score = Math.round(sc);
    G.ach.checkGame(game.slug, lastSave);
    if (G.LOGGED_IN && game.tracked) {
      G.cloud.markDirty(game.dir);
      if (!cloudTimer) {
        cloudTimer = setTimeout(async () => {
          cloudTimer = null;
          const r = await G.cloud.push(game.dir);
          if (r.status === 409) onCloudConflict();
        }, (Number(S().autosave) || 30) * 1000);
      }
    }
  }
  async function onCloudConflict() {
    const keep = await G.modal({
      title: "SAVED ON ANOTHER DEVICE",
      html: "<p>Your cloud save for this game changed on another device while you were playing. Keep this device's progress, or switch to the cloud version?</p>",
      dismissable: false,
      actions: [{ label: "USE CLOUD", variant: "secondary", value: "cloud" }, { label: "KEEP THIS DEVICE", variant: "primary", value: "local", autofocus: true }],
    }).result;
    if (keep === "local") G.cloud.push(game.dir, { force: true });
    else { const sv = await G.cloud.fetchSave(game.dir); if (sv) { G.store.setRaw("gg:save:" + game.dir, sv.data); G.store.set("gg:savemeta:" + game.dir, { v: sv.version, dirty: false, t: Date.now() }); restart(); } }
  }
  function onOutcome(outcome) {
    G.recordOutcome(session, outcome);
    G.audio.play(outcome === "win" ? "win" : "gameover");
    $("#again-btn").hidden = outcome !== "lose";
    renderStats();
    // A finished game is a checkpoint: back it up now instead of waiting
    // for the autosave timer (the game usually saves right around the win).
    if (G.LOGGED_IN && game.tracked) {
      setTimeout(async () => {
        if (!G.cloud.meta(game.dir).dirty) return;
        clearTimeout(cloudTimer);
        cloudTimer = null;
        const r = await G.cloud.push(game.dir, { silent: true });
        if (r.status === 409) onCloudConflict();
      }, 1200);
    }
  }

  // ------------------------------------------------------------------
  // Pause
  // ------------------------------------------------------------------
  function setPause(p) {
    if (!loaded || !game.playable || game.external) return;
    if (p === paused) return;
    paused = p;
    pauseEl.hidden = !p;
    toFrame({ type: p ? "pause" : "resume" });
    $("#btn-pause").setAttribute("aria-label", p ? "Resume (Esc)" : "Pause (Esc)");
    $("#btn-pause").innerHTML = G.icon(p ? "play" : "pause");
    if (p) { G.audio.play("open"); setTimeout(() => $("#p-resume").focus(), 20); }
    else { G.audio.play("close"); try { frame.focus(); frame.contentWindow.focus(); } catch (e) { /* ignore */ } }
  }
  function togglePause() { if (!tutorialOpen) setPause(!paused); }
  $("#btn-pause").addEventListener("click", togglePause);
  $("#p-resume").addEventListener("click", () => setPause(false));
  $("#p-restart").addEventListener("click", () => { setPause(false); restart(); });
  pauseEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.tagName !== "A" && e.target.id !== "p-restart") { e.preventDefault(); setPause(false); }
  });
  function restart() {
    if (!loaded) return;
    loaded = false;
    lastSave = null;
    $("#again-btn").hidden = true;
    try { frame.contentWindow.location.reload(); }
    catch (e) { const src = frame.src; frame.src = "about:blank"; frame.src = src; }
    loading.hidden = false;
    setProgress(50);
  }
  $("#again-btn").addEventListener("click", () => restart());

  // ------------------------------------------------------------------
  // Tutorial
  // ------------------------------------------------------------------
  let step = 0;
  const tutKey = "tutorial:" + game.slug + ":completed";
  function renderStep() {
    const steps = game.tutorial;
    const s = steps[step];
    $("#tut-step").textContent = `${step + 1} / ${steps.length} — ${s.title.toUpperCase()}`;
    $("#tut-body").textContent = s.body;
    $("#tut-dots").innerHTML = steps.map((_, i) => `<i class="${i === step ? "on" : ""}"></i>`).join("");
    $("#tut-next").textContent = step === steps.length - 1 ? "LET'S PLAY" : "NEXT";
  }
  function openTutorial() {
    if (game.ownTutorial && loaded && !game.external) {
      // Cozy games ship a richer in-game guide on the H key.
      try {
        const d = frame.contentDocument;
        ["keydown", "keyup"].forEach((type) => d.dispatchEvent(new KeyboardEvent(type, { key: "h", code: "KeyH", keyCode: 72, which: 72, bubbles: true })));
        frame.contentWindow.focus();
      } catch (e) { /* ignore */ }
      return;
    }
    if (!game.tutorial.length) return;
    step = 0;
    tutorialOpen = true;
    if (loaded && !paused) toFrame({ type: "pause" });
    tutEl.hidden = false;
    renderStep();
    setTimeout(() => $("#tut-next").focus(), 20);
  }
  function closeTutorial() {
    tutorialOpen = false;
    tutEl.hidden = true;
    G.store.setRaw(tutKey, "1");
    if (loaded && !paused) toFrame({ type: "resume" });
    try { frame.focus(); frame.contentWindow.focus(); } catch (e) { /* ignore */ }
  }
  $("#tut-next").addEventListener("click", () => {
    if (step < game.tutorial.length - 1) { step++; renderStep(); G.audio.play("click"); } else closeTutorial();
  });
  $("#tut-skip").addEventListener("click", closeTutorial);
  tutEl.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); closeTutorial(); } });
  function maybeAutoTutorial() {
    if (game.ownTutorial || game.external || !game.tutorial.length) return;
    if (!S().tutorials || G.store.raw(tutKey)) return;
    setTimeout(openTutorial, 500);
  }
  $("#btn-help").addEventListener("click", openTutorial);
  $("#help-btn-2").addEventListener("click", () => { cabinet.scrollIntoView({ behavior: "smooth", block: "center" }); openTutorial(); });

  // ------------------------------------------------------------------
  // Mute, fullscreen, options
  // ------------------------------------------------------------------
  function renderMute() {
    const m = S().muted;
    const b = $("#btn-mute");
    b.setAttribute("aria-pressed", String(!!m));
    b.setAttribute("aria-label", m ? "Unmute (M)" : "Mute (M)");
    b.innerHTML = G.icon(m ? "mute" : "speaker");
  }
  $("#btn-mute").addEventListener("click", () => { G.setSetting("muted", !S().muted); });
  document.addEventListener("gg:settings", () => {
    renderMute();
    toFrame({ type: "volume" });
    fpsEl.hidden = !S().fps;
    toFrame({ type: "fps", on: !!S().fps });
  });
  renderMute();

  function isFs() { return document.fullscreenElement === cabinet || cabinet.classList.contains("pseudo-fs"); }
  function toggleFs() {
    if (isFs()) {
      if (document.fullscreenElement) document.exitFullscreen();
      cabinet.classList.remove("pseudo-fs");
      document.body.style.overflow = "";
    } else if (cabinet.requestFullscreen && !/iPhone|iPod/.test(navigator.userAgent)) {
      cabinet.requestFullscreen().catch(() => pseudoFs());
    } else pseudoFs();
    setTimeout(() => { try { frame.contentWindow.focus(); } catch (e) { /* ignore */ } }, 50);
  }
  function pseudoFs() { cabinet.classList.add("pseudo-fs"); document.body.style.overflow = "hidden"; window.scrollTo(0, 1); }
  $("#btn-fs").addEventListener("click", toggleFs);
  $("#fs-exit").addEventListener("click", toggleFs);

  const optsBtn = $("#btn-opts"), optsMenu = $("#opts-menu");
  optsBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    const open = optsMenu.hidden;
    optsMenu.hidden = !open;
    optsBtn.setAttribute("aria-expanded", String(open));
    if (open) optsMenu.querySelector("button").focus();
  });
  document.addEventListener("click", (e) => { if (!optsMenu.hidden && !optsMenu.contains(e.target)) { optsMenu.hidden = true; optsBtn.setAttribute("aria-expanded", "false"); } });
  optsMenu.addEventListener("keydown", (e) => { if (e.key === "Escape") { optsMenu.hidden = true; optsBtn.focus(); } });
  optsMenu.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-opt]");
    if (!b) return;
    optsMenu.hidden = true;
    const opt = b.dataset.opt;
    if (opt === "restart") restart();
    else if (opt === "crt") G.setSetting("crt", !S().crt);
    else if (opt === "fps") G.setSetting("fps", !S().fps);
    else if (opt === "reset") {
      const ok = await G.confirm("RESET SAVE?", `<p>This deletes your <strong>${G.esc(game.title)}</strong> save on this device${G.LOGGED_IN ? " and in the cloud" : ""}. Achievements you've earned stay.</p>`, { danger: true, ok: "RESET" });
      if (!ok) return;
      G.store.del("gg:save:" + game.dir);
      G.store.del("gg:savemeta:" + game.dir);
      if (G.LOGGED_IN) await G.api("DELETE", `/api/saves/${encodeURIComponent(game.dir)}/auto`);
      G.toast({ type: "success", title: "SAVE RESET", icon: "trash" });
      restart();
    }
  });

  // ------------------------------------------------------------------
  // Keyboard on the host page
  // ------------------------------------------------------------------
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
    if (document.querySelector(".modal-backdrop")) return;
    if (e.key === "Escape") {
      if (tutorialOpen) return;
      if (!optsMenu.hidden) return;
      if (cabinet.classList.contains("pseudo-fs") && !paused) { toggleFs(); return; }
      e.preventDefault(); togglePause();
    } else if (e.key === "?") { e.preventDefault(); openTutorial(); }
    else if (e.key === "f" || e.key === "F") { e.preventDefault(); toggleFs(); }
  });

  // ------------------------------------------------------------------
  // Leaving: confirm mid-game, then shutter.
  // ------------------------------------------------------------------
  function midGame() { return session && loaded && session.seconds > 10 && Date.now() - lastInput < 120000 && !game.external; }
  async function leave(href) {
    if (leaving) return;
    if (S().confirmLeave && midGame()) {
      if (paused === false && loaded) toFrame({ type: "pause" });
      const ok = await G.confirm("LEAVE THIS GAME?", "<p>Your progress is saved on this device, so you can pick up later.</p>", { ok: "LEAVE", cancel: "KEEP PLAYING" });
      if (!ok) { if (!paused && loaded) toFrame({ type: "resume" }); return; }
    }
    leaving = true;
    flush(true);
    G.shutterTo(href);
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || a.target === "_blank" || a.hasAttribute("download")) return;
    const href = a.getAttribute("href");
    if (!href || href.startsWith("#") || /^https?:/i.test(href) || href.startsWith("/api/")) return;
    e.preventDefault();
    leave(href);
  });
  window.addEventListener("beforeunload", (e) => {
    if (leaving || !S().confirmLeave || !midGame() || Date.now() - lastInput > 30000) return;
    e.preventDefault();
    e.returnValue = "";
  });

  // ------------------------------------------------------------------
  // Achievements sidebar + per-game stats
  // ------------------------------------------------------------------
  function renderAchievements() {
    const list = $("#ach-list");
    if (!list) return;
    const defs = G.ach.forGame(game.slug);
    const un = G.ach.all();
    const ctx = G.ach.ctxFor(game.slug, currentSave());
    let earned = 0;
    const sorted = defs.slice().sort((a, b) => (un[b.id] ? 1 : 0) - (un[a.id] ? 1 : 0));
    list.innerHTML = sorted.map((a) => {
      const got = un[a.id];
      if (got) earned++;
      if (!got && a.secret) {
        return `<li class="ach locked secret"><span class="ic">${G.icon("lock")}</span><div><div class="nm">???</div><div class="ds">Secret achievement</div></div></li>`;
      }
      let bar = "";
      if (!got) {
        const p = G.ach.progress(a.rule, ctx);
        if (p && p.need > 0 && p.cur > 0) {
          const pct = Math.min(100, Math.round((p.cur / p.need) * 100));
          bar = `<div class="bar" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><i style="width:${pct}%"></i></div>`;
        }
      }
      return `<li class="ach ${got ? "" : "locked"}"><span class="ic">${G.icon(got ? "trophy" : "lock")}</span><div>
        <div class="nm">${G.esc(a.name)}</div><div class="ds">${G.esc(a.desc)}</div>
        ${got ? `<div class="dt">UNLOCKED ${new Date(got).toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }).toUpperCase()}</div>` : bar}</div></li>`;
    }).join("");
    $("#ach-count").textContent = `${earned} / ${defs.length}`;
  }
  function renderStats() {
    const el = $("#game-stats");
    if (!el) return;
    const gs = G.gameStats(game.slug) || {};
    const cells = [["Plays", gs.plays || 0], ["Time played", G.fmtDuration(gs.seconds || 0)]];
    if (game.wins) cells.push(["Wins", gs.wins || 0]);
    if (game.hud[0]) { const v = hudValue(0); if (v != null) cells.push([game.hud[0][0].toLowerCase(), G.fmtNum(v)]); }
    if (gs.last) cells.push(["Last played", G.timeAgo(gs.last)]);
    el.innerHTML = cells.map(([l, n]) => `<div class="mini-stat"><div class="n">${G.esc(n)}</div><div class="l">${G.esc(l)}</div></div>`).join("");
  }
  document.addEventListener("gg:unlocked", (e) => { if (e.detail.def.game === game.slug) renderAchievements(); });

  // ------------------------------------------------------------------
  // Orientation hint
  // ------------------------------------------------------------------
  const hint = $("#rotate-hint");
  function orient() {
    if (!hint) return;
    hint.classList.toggle("show", window.innerWidth < 768 && window.innerHeight > window.innerWidth);
  }
  window.addEventListener("resize", orient);
  orient();

  renderAchievements();
  renderStats();
  renderHud();
  launch();
})();
