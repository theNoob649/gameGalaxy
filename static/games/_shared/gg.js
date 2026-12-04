// Shared helper loaded by every game iframe (before the game's own code).
//
// Game API (unchanged for existing games, plus GG.unlock):
//   GG.save(slug, value)      save to localStorage + tell the host page
//   GG.load(slug, fallback)   read a save
//   GG.youWin(title, sub, {onRestart})   end-of-game overlay (win)
//   GG.youLose(title, sub, {onRestart})  end-of-game overlay (lose)
//   GG.unlock(key)            unlock a "custom" achievement for this game
//
// Host integration (all automatic, no per-game wiring):
//   * pause: a virtual clock wraps requestAnimationFrame, performance.now,
//     setTimeout and setInterval so the host's pause menu can freeze any game
//   * volume: every AudioContext routes through a gain node that follows the
//     site's volume / mute / SFX settings
//   * events: save, win, lose, unlock, secrets and Escape go to the host
(function () {
  "use strict";
  const pendingLoads = new Map();
  let counter = 0;
  const inFrame = window.parent && window.parent !== window;

  function post(msg) {
    if (!inFrame) return;
    try { window.parent.postMessage(Object.assign({ source: "gg" }, msg), location.origin); } catch (_) { /* ignore */ }
  }

  // ------------------------------------------------------------------
  // Saves
  // ------------------------------------------------------------------
  function localKey(slug) { return "gg:save:" + slug; }
  function save(slug, value) {
    const payload = typeof value === "string" ? value : JSON.stringify(value);
    try { localStorage.setItem(localKey(slug), payload); } catch (_) { /* ignore */ }
    post({ type: "save", slug, payload });
  }
  function load(slug, fallback) {
    let raw = null;
    try { raw = localStorage.getItem(localKey(slug)); } catch (_) { /* ignore */ }
    if (raw == null) return fallback === undefined ? null : fallback;
    try { return JSON.parse(raw); } catch (_) { return raw; }
  }
  function loadFromHost(slug) {
    return new Promise((resolve) => {
      const requestId = ++counter;
      pendingLoads.set(requestId, resolve);
      post({ type: "load", slug, requestId });
      setTimeout(() => { if (pendingLoads.has(requestId)) { pendingLoads.delete(requestId); resolve(load(slug, null)); } }, 1500);
    });
  }
  function unlock(key) { post({ type: "unlock", key: String(key) }); }

  // ------------------------------------------------------------------
  // Virtual clock (pause)
  // ------------------------------------------------------------------
  const realNow = performance.now.bind(performance);
  const realRAF = window.requestAnimationFrame.bind(window);
  const realCAF = window.cancelAnimationFrame.bind(window);
  const realST = window.setTimeout.bind(window);
  const realCT = window.clearTimeout.bind(window);
  const realSI = window.setInterval.bind(window);
  let paused = false, pauseStart = 0, offset = 0;
  let nextRaf = 1;
  const liveRaf = new Map();   // our id -> real id
  const heldRaf = new Map();   // our id -> callback (fired while paused)
  const heldTimers = new Map(); // real id -> fn (fired while paused)
  let frames = 0, fpsOn = false;

  performance.now = function () { return (paused ? pauseStart : realNow()) - offset; };
  window.requestAnimationFrame = function (cb) {
    const id = nextRaf++;
    const rid = realRAF(function (ts) {
      liveRaf.delete(id);
      if (paused) { heldRaf.set(id, cb); return; }
      frames++;
      cb(ts - offset);
    });
    liveRaf.set(id, rid);
    return id;
  };
  window.cancelAnimationFrame = function (id) {
    if (liveRaf.has(id)) { realCAF(liveRaf.get(id)); liveRaf.delete(id); }
    heldRaf.delete(id);
  };
  window.setTimeout = function (fn, ms) {
    if (typeof fn !== "function") return realST.apply(window, arguments);
    const args = Array.prototype.slice.call(arguments, 2);
    let rid;
    const run = function () { if (paused) heldTimers.set(rid, function () { fn.apply(window, args); }); else fn.apply(window, args); };
    rid = realST(run, ms);
    return rid;
  };
  window.clearTimeout = function (id) { heldTimers.delete(id); realCT(id); };
  window.setInterval = function (fn, ms) {
    if (typeof fn !== "function") return realSI.apply(window, arguments);
    const args = Array.prototype.slice.call(arguments, 2);
    return realSI(function () { if (!paused) fn.apply(window, args); }, ms);
  };

  let pauseStyle = null;
  function setPaused(p) {
    if (p === paused) return;
    if (p) {
      paused = true;
      pauseStart = realNow();
      contexts.forEach((c) => { try { if (c.state === "running") { c.suspend(); c.__ggSuspended = true; } } catch (_) { /* ignore */ } });
      pauseStyle = document.createElement("style");
      pauseStyle.textContent = "*,*::before,*::after{animation-play-state:paused!important}";
      (document.head || document.documentElement).appendChild(pauseStyle);
    } else {
      offset += realNow() - pauseStart;
      paused = false;
      if (pauseStyle) { pauseStyle.remove(); pauseStyle = null; }
      contexts.forEach((c) => { try { if (c.__ggSuspended) { c.resume(); c.__ggSuspended = false; } } catch (_) { /* ignore */ } });
      const cbs = Array.from(heldRaf.values());
      heldRaf.clear();
      if (cbs.length) realRAF(function (ts) { cbs.forEach((cb) => { frames++; cb(ts - offset); }); });
      const timers = Array.from(heldTimers.values());
      heldTimers.clear();
      timers.forEach((f) => { try { f(); } catch (e) { console.error(e); } });
    }
  }
  realSI(function () {
    if (fpsOn) post({ type: "fps", fps: paused ? 0 : frames });
    frames = 0;
  }, 1000);

  // ------------------------------------------------------------------
  // Audio: route every AudioContext through a site-controlled gain.
  // ------------------------------------------------------------------
  const contexts = [];
  function siteVolume() {
    let s = {};
    try { s = JSON.parse(localStorage.getItem("gg:settings:v1") || "{}") || {}; } catch (_) { /* ignore */ }
    if (s.muted || s.sfx === false) return 0;
    const v = typeof s.volume === "number" ? s.volume : 70;
    return Math.max(0, Math.min(1, v / 100)) / 0.7; // 70% (the default) = the game's own mix
  }
  let volume = siteVolume();
  const NativeAC = window.AudioContext || window.webkitAudioContext;
  if (NativeAC) {
    class GGAudioContext extends NativeAC {
      constructor(opts) {
        super(opts);
        const g = super.createGain();
        g.gain.value = volume;
        g.connect(super.destination);
        this.__ggGain = g;
        contexts.push(this);
      }
      get destination() { return this.__ggGain || super.destination; }
    }
    window.AudioContext = GGAudioContext;
    if (window.webkitAudioContext) window.webkitAudioContext = GGAudioContext;
  }
  function applyVolume() {
    volume = siteVolume();
    contexts.forEach((c) => { try { c.__ggGain.gain.value = volume; } catch (_) { /* ignore */ } });
    document.querySelectorAll("audio, video").forEach((m) => { m.volume = Math.min(1, volume * 0.7); });
  }
  window.addEventListener("storage", (e) => { if (e.key === "gg:settings:v1") applyVolume(); });

  // ------------------------------------------------------------------
  // Messages from the host page
  // ------------------------------------------------------------------
  window.addEventListener("message", (ev) => {
    if (ev.origin !== location.origin) return;
    const msg = ev.data;
    if (!msg || msg.source !== "gg-host") return;
    if (msg.type === "load-result" && pendingLoads.has(msg.requestId)) {
      const resolve = pendingLoads.get(msg.requestId);
      pendingLoads.delete(msg.requestId);
      resolve(msg.payload);
    } else if (msg.type === "pause") setPaused(true);
    else if (msg.type === "resume") setPaused(false);
    else if (msg.type === "volume") applyVolume();
    else if (msg.type === "fps") fpsOn = !!msg.on;
  });

  // ------------------------------------------------------------------
  // Keys: Escape -> host pause, Konami, "gg" on the lose screen.
  // ------------------------------------------------------------------
  const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
  let kPos = 0;
  let ggBuf = "";
  window.addEventListener("keydown", (e) => {
    const k = e.key && e.key.length === 1 ? e.key.toLowerCase() : e.key;
    if (k === KONAMI[kPos]) { kPos++; if (kPos === KONAMI.length) { kPos = 0; post({ type: "secret", id: "konami" }); } }
    else kPos = k === KONAMI[0] ? 1 : 0;
    if (document.getElementById("gg-win-overlay") && document.getElementById("gg-win-overlay").dataset.kind === "lose") {
      ggBuf = (ggBuf + (k || "")).slice(-2);
      if (ggBuf === "gg") post({ type: "secret", id: "gg" });
    }
    if (e.key === "Escape") {
      realST(() => { if (!e.defaultPrevented) post({ type: "key", key: "Escape" }); }, 0);
    }
  });

  // ------------------------------------------------------------------
  // End-of-game overlay (arcade style)
  // ------------------------------------------------------------------
  function ensureStyle() {
    if (document.getElementById("gg-win-style")) return;
    const st = document.createElement("style");
    st.id = "gg-win-style";
    st.textContent = `
@font-face { font-family: "GG Pixel"; src: url("/static/fonts/press-start-2p.woff2") format("woff2"); font-display: swap; }
@keyframes gg-fade { from { opacity: 0 } to { opacity: 1 } }
@keyframes gg-pop { from { transform: scale(.9); opacity: 0 } to { transform: none; opacity: 1 } }
#gg-win-overlay { position: fixed; inset: 0; z-index: 99999; display: grid; place-items: center; padding: 20px;
  background: rgba(5, 7, 15, .88); font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
  animation: gg-fade .18s ease-out; }
#gg-win-overlay .gg-card { text-align: center; max-width: 560px; width: 100%; animation: gg-pop .18s ease-out; }
#gg-win-overlay .gg-h { font-family: "GG Pixel", ui-monospace, monospace; line-height: 1.2; font-size: clamp(28px, 8vw, 64px); margin: 0; }
#gg-win-overlay[data-kind="lose"] .gg-h { color: #FF3131; text-shadow: -2px 0 0 rgba(255,0,100,.6), 2px 0 0 rgba(0,200,255,.5), 0 0 20px rgba(255,49,49,.5); }
#gg-win-overlay[data-kind="win"] .gg-h { color: #FFE800; text-shadow: -2px 0 0 rgba(255,0,100,.5), 2px 0 0 rgba(0,200,255,.5), 0 0 20px rgba(255,232,0,.45); }
#gg-win-overlay .gg-t { font-family: "GG Pixel", ui-monospace, monospace; font-size: 12px; color: #A3A7BD; margin: 16px 0 6px; line-height: 1.6; }
#gg-win-overlay .gg-s { color: #C9CCDD; font-size: 16px; line-height: 1.5; margin: 8px 0 26px; }
#gg-win-overlay .gg-row { display: flex; gap: 12px; justify-content: center; flex-wrap: wrap; }
#gg-win-overlay button { font-family: "GG Pixel", ui-monospace, monospace; font-size: 12px; padding: 14px 22px; min-height: 48px;
  border-radius: 4px; cursor: pointer; border: 2px solid #9A8FF0; background: transparent; color: #E8E9F0; text-transform: uppercase; }
#gg-win-overlay button.gg-primary { background: #8478E6; color: #0B0F1E; }
#gg-win-overlay button:hover { box-shadow: 0 0 12px rgba(132,120,230,.5); }
#gg-win-overlay button:active { transform: translateY(2px); }
#gg-win-overlay button:focus-visible { outline: 2px solid #FFE800; outline-offset: 3px; }
#gg-win-overlay .gg-hint { margin-top: 18px; font-size: 12px; color: #6B718A; }`;
    (document.head || document.documentElement).appendChild(st);
  }
  function showOverlay(opts) {
    if (document.getElementById("gg-win-overlay")) return;
    ensureStyle();
    const ov = document.createElement("div");
    ov.id = "gg-win-overlay";
    ov.dataset.kind = opts.kind;
    ov.setAttribute("role", "dialog");
    ov.setAttribute("aria-modal", "true");
    const card = document.createElement("div");
    card.className = "gg-card";
    const h = document.createElement("h2");
    h.className = "gg-h";
    h.textContent = opts.kind === "lose" ? "GAME OVER" : "YOU WIN!";
    card.appendChild(h);
    const custom = (opts.title || "").trim();
    if (custom && !/^(you (win|lose)!?|game over)$/i.test(custom)) {
      const t = document.createElement("div");
      t.className = "gg-t";
      t.textContent = custom.toUpperCase();
      card.appendChild(t);
    }
    const s = document.createElement("div");
    s.className = "gg-s";
    s.textContent = opts.subtitle || "";
    card.appendChild(s);
    const row = document.createElement("div");
    row.className = "gg-row";
    const again = document.createElement("button");
    again.className = "gg-primary";
    again.textContent = "Play again";
    again.addEventListener("click", () => {
      ov.remove();
      if (typeof opts.onRestart === "function") opts.onRestart();
      else location.reload();
    });
    const cont = document.createElement("button");
    cont.textContent = "Continue";
    cont.addEventListener("click", () => ov.remove());
    row.appendChild(again);
    row.appendChild(cont);
    if (inFrame) {
      const hub = document.createElement("button");
      hub.textContent = "Back to hub";
      hub.addEventListener("click", () => post({ type: "nav", to: "/" }));
      row.appendChild(hub);
    }
    card.appendChild(row);
    if (opts.kind === "lose") {
      const hint = document.createElement("div");
      hint.className = "gg-hint";
      hint.textContent = "Good game.";
      card.appendChild(hint);
    }
    ov.appendChild(card);
    ov.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { e.preventDefault(); ov.remove(); }
    });
    document.body.appendChild(ov);
    realST(() => again.focus(), 30);
  }
  function youWin(title, subtitle, opts) {
    post({ type: "win", title: title || "", subtitle: subtitle || "" });
    showOverlay({ kind: "win", title, subtitle, onRestart: opts && opts.onRestart });
  }
  function youLose(title, subtitle, opts) {
    post({ type: "lose", title: title || "", subtitle: subtitle || "" });
    ggBuf = "";
    showOverlay({ kind: "lose", title, subtitle, onRestart: opts && opts.onRestart });
  }

  // Click flash on every .game-btn, plus a UI click sound from the host.
  let lastClick = 0;
  document.addEventListener("click", (e) => {
    const btn = e.target.closest && e.target.closest(".game-btn");
    if (!btn) return;
    btn.classList.remove("flash");
    void btn.offsetWidth;
    btn.classList.add("flash");
    const now = realNow();
    if (now - lastClick > 60) { lastClick = now; post({ type: "click" }); }
  }, true);

  window.GG = { save, load, loadFromHost, youWin, youLose, unlock };
  post({ type: "hello" });
})();
