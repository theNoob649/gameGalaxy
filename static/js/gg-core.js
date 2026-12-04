/* Game Galaxy core: settings, theme, sound, toasts, modals, stats, streaks,
   achievements, cloud sync, shortcuts and small site-wide behaviors.
   Exposes window.Galaxy. Loaded (deferred) on every page after /gg-data.js. */
(function () {
  "use strict";

  const PAGE = JSON.parse(document.getElementById("gg-page").textContent || "{}");
  const DATA = window.GG_DATA || { games: [], achievements: [], categories: [] };
  const SPRITE = window.GG_SPRITE || "";
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const LOGGED_IN = !!PAGE.user;
  const REDUCED = () => document.documentElement.dataset.motion === "reduced";

  // ------------------------------------------------------------------
  // Storage + small utils
  // ------------------------------------------------------------------
  const store = {
    get(k, d) {
      try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; }
    },
    set(k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; }
    },
    raw(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    setRaw(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } },
    keys() { try { return Object.keys(localStorage); } catch (e) { return []; } },
  };

  const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ESC[c]);
  const icon = (name, cls) =>
    `<svg class="px-icon ${cls || ""}" aria-hidden="true" focusable="false"><use href="${SPRITE}#i-${name}"/></svg>`;

  function dayKey(d) {
    d = d || new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function addDays(key, n) {
    const [y, m, dd] = key.split("-").map(Number);
    return dayKey(new Date(y, m - 1, dd + n));
  }
  function fmtDuration(sec) {
    sec = Math.max(0, Math.round(sec || 0));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
    if (h) return `${h}h ${m}m`;
    if (m) return `${m}m`;
    return `${sec}s`;
  }
  function fmtNum(n) {
    if (typeof n !== "number" || !isFinite(n)) return n == null ? "-" : String(n);
    const a = Math.abs(n);
    if (a >= 1e12) return (n / 1e12).toFixed(1).replace(/\.0$/, "") + "T";
    if (a >= 1e9) return (n / 1e9).toFixed(1).replace(/\.0$/, "") + "B";
    if (a >= 1e6) return (n / 1e6).toFixed(1).replace(/\.0$/, "") + "M";
    if (a >= 1e4) return (n / 1e3).toFixed(1).replace(/\.0$/, "") + "K";
    return String(Math.round(n * 100) / 100);
  }
  function timeAgo(ms) {
    const s = Math.round((Date.now() - ms) / 1000);
    if (s < 60) return "just now";
    if (s < 3600) return Math.floor(s / 60) + " min ago";
    if (s < 86400) { const h = Math.floor(s / 3600); return h + (h === 1 ? " hour ago" : " hours ago"); }
    const d = Math.floor(s / 86400);
    if (d < 30) return d + (d === 1 ? " day ago" : " days ago");
    return new Date(ms).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  }
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  // ------------------------------------------------------------------
  // Catalog
  // ------------------------------------------------------------------
  const GAMES = DATA.games;
  const BY_SLUG = {}, BY_DIR = {};
  GAMES.forEach((g) => { BY_SLUG[g.slug] = g; BY_DIR[g.dir] = g; });
  const DEFS = DATA.achievements;
  const DEF_BY_ID = {};
  const DEFS_BY_GAME = {};
  DEFS.forEach((a) => {
    DEF_BY_ID[a.id] = a;
    if (a.game) (DEFS_BY_GAME[a.game] = DEFS_BY_GAME[a.game] || []).push(a);
  });

  function readSave(dir) {
    const raw = store.raw("gg:save:" + dir);
    if (raw == null) return null;
    try { return JSON.parse(raw); } catch (e) { return raw; }
  }

  // ------------------------------------------------------------------
  // API (CSRF double-submit, retry with backoff on network errors)
  // ------------------------------------------------------------------
  function csrf() {
    const m = document.cookie.match(/(?:^|; )gg_csrf=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : PAGE.csrf || "";
  }
  let netToastShown = false;
  async function api(method, path, body, opts) {
    opts = opts || {};
    const retries = opts.retries == null ? (method === "GET" ? 2 : 0) : opts.retries;
    for (let attempt = 0; ; attempt++) {
      try {
        const res = await fetch(path, {
          method,
          credentials: "same-origin",
          keepalive: !!opts.keepalive,
          headers: Object.assign({ "X-CSRF-Token": csrf() }, body !== undefined ? { "Content-Type": "application/json" } : {}),
          body: body !== undefined ? JSON.stringify(body) : undefined,
        });
        let data = null;
        try { data = await res.json(); } catch (e) { data = { ok: false, error: "Unexpected response." }; }
        data.status = res.status;
        return data;
      } catch (e) {
        if (attempt >= retries) {
          if (!opts.quiet) toast({ type: "danger", title: "OFFLINE", msg: "Can't reach the server. Your progress is still saved on this device.", icon: "cloud" });
          return { ok: false, status: 0, error: "Can't reach the server." };
        }
        if (!netToastShown && !opts.quiet) {
          netToastShown = true;
          toast({ type: "danger", title: "CONNECTION", msg: "Can't reach the server. Trying again...", icon: "cloud", timeout: 4000 });
        }
        await new Promise((r) => setTimeout(r, 500 * Math.pow(2, attempt)));
      }
    }
  }

  // ------------------------------------------------------------------
  // Settings
  // ------------------------------------------------------------------
  const DEFAULTS = {
    theme: "system", tint: "purple", accent: "#8478E6", crt: true, bg: "full", motion: "auto",
    fontSize: "md", glow: true, volume: 70, muted: false, music: true, sfx: true, ui: true,
    autosave: 30, tutorials: true, confirmLeave: true, fps: false, keys: "arrows",
  };
  const TINTS = {
    none: "transparent", purple: "rgba(132,120,230,0.04)", orange: "rgba(251,106,60,0.04)",
    green: "rgba(74,222,128,0.04)", blue: "rgba(0,229,255,0.04)", rose: "rgba(255,62,181,0.04)",
  };
  let localSettings = store.get("gg:settings:v1", null);
  const hadLocalSettings = !!localSettings;
  let settings = Object.assign({}, DEFAULTS, localSettings || {});
  if (!hadLocalSettings && window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) settings.bg = "reduced";

  function hexToRgb(h) {
    const n = parseInt(h.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function mix(rgb, target, t) {
    return "#" + rgb.map((c, i) => Math.round(c + (target[i] - c) * t).toString(16).padStart(2, "0")).join("");
  }
  function applyAccent() {
    const d = document.documentElement.style;
    const a = settings.accent;
    if (!a || !/^#[0-9a-f]{6}$/i.test(a) || a.toLowerCase() === "#8478e6") {
      ["--color-accent", "--color-accent-hover", "--color-accent-dim", "--color-accent-glow"].forEach((p) => d.removeProperty(p));
      return;
    }
    const rgb = hexToRgb(a);
    const light = document.documentElement.dataset.theme === "light";
    const base = light ? mix(rgb, [0, 0, 0], 0.18) : a;
    d.setProperty("--color-accent", base);
    d.setProperty("--color-accent-hover", light ? mix(rgb, [0, 0, 0], 0.3) : mix(rgb, [255, 255, 255], 0.18));
    d.setProperty("--color-accent-dim", light ? mix(rgb, [255, 255, 255], 0.45) : mix(rgb, [0, 0, 0], 0.3));
    d.setProperty("--color-accent-glow", `rgba(${rgb.join(",")},${light ? 0.3 : 0.4})`);
  }
  function resolvedTheme() {
    if (settings.theme === "light" || settings.theme === "dark") return settings.theme;
    return window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  function applySettings() {
    const d = document.documentElement;
    d.dataset.theme = resolvedTheme();
    d.dataset.font = settings.fontSize;
    d.dataset.crt = settings.crt ? "on" : "off";
    d.dataset.glow = settings.glow ? "on" : "off";
    const osReduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    d.dataset.motion = settings.motion === "full" ? "full" : settings.motion === "reduced" || osReduce ? "reduced" : "auto";
    d.style.setProperty("--tint", TINTS[settings.tint] || TINTS.purple);
    applyAccent();
    const meta = $('meta[name="theme-color"]');
    if (meta) meta.content = d.dataset.theme === "light" ? "#F5F6FA" : "#0B0F1E";
    audio.applyVolume();
    document.dispatchEvent(new CustomEvent("gg:settings", { detail: settings }));
  }
  const pushSettings = debounce(() => {
    if (!LOGGED_IN) return;
    api("PATCH", "/api/settings", { settings }, { quiet: true });
  }, 1200);

  // Purist: theme moved away from System, then back again.
  function trackPurist(prev, next) {
    if (prev === next) return;
    const p = store.get("gg:purist", 0);
    if (prev === "system" && next !== "system") store.set("gg:purist", 1);
    else if (next === "system" && p === 1) { store.set("gg:purist", 2); ach.unlock("secret.purist"); }
  }
  function setSetting(key, value) {
    const prev = settings[key];
    if (prev === value) return;
    settings[key] = value;
    settings._t = Date.now();
    store.set("gg:settings:v1", settings);
    if (key === "theme") trackPurist(prev, value);
    applySettings();
    pushSettings();
  }
  if (window.matchMedia) {
    const mq = matchMedia("(prefers-color-scheme: light)");
    (mq.addEventListener ? mq.addEventListener.bind(mq, "change") : mq.addListener.bind(mq))(() => {
      if (settings.theme === "system") applySettings();
    });
  }
  window.addEventListener("storage", (e) => {
    if (e.key === "gg:settings:v1" && e.newValue) {
      try { settings = Object.assign({}, DEFAULTS, JSON.parse(e.newValue)); applySettings(); } catch (err) { /* ignore */ }
    }
  });

  // ------------------------------------------------------------------
  // Sound: tiny 8-bit synth, no audio files.
  // ------------------------------------------------------------------
  const audio = (function () {
    let ctx = null, master = null, musicGain = null, musicTimer = null, musicOn = false;
    function ensure() {
      if (ctx) return ctx;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      master.connect(ctx.destination);
      musicGain = ctx.createGain();
      musicGain.gain.value = 0.2;
      musicGain.connect(master);
      applyVolume();
      return ctx;
    }
    function vol() { return settings.muted ? 0 : Math.max(0, Math.min(1, settings.volume / 100)); }
    function applyVolume() { if (master) master.gain.value = vol() * 0.5; }
    function unlock() { const c = ensure(); if (c && c.state === "suspended") c.resume(); }
    ["pointerdown", "keydown", "touchstart"].forEach((ev) => window.addEventListener(ev, unlock, { capture: true, passive: true }));

    function tone(freq, dur, opts) {
      opts = opts || {};
      const c = ctx; if (!c || c.state !== "running") return;
      const t0 = c.currentTime + (opts.delay || 0);
      const o = c.createOscillator(), g = c.createGain();
      o.type = opts.type || "square";
      o.frequency.setValueAtTime(freq, t0);
      if (opts.to) o.frequency.exponentialRampToValueAtTime(opts.to, t0 + dur);
      const v = opts.vol == null ? 0.25 : opts.vol;
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(v, t0 + 0.006);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g); g.connect(opts.bus || master);
      o.start(t0); o.stop(t0 + dur + 0.02);
    }
    function noise(dur, from, to, opts) {
      opts = opts || {};
      const c = ctx; if (!c || c.state !== "running") return;
      const t0 = c.currentTime + (opts.delay || 0);
      const len = Math.floor(c.sampleRate * dur);
      const buf = c.createBuffer(1, len, c.sampleRate);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
      const src = c.createBufferSource(); src.buffer = buf;
      const f = c.createBiquadFilter(); f.type = "bandpass"; f.Q.value = 1.2;
      f.frequency.setValueAtTime(from, t0); f.frequency.exponentialRampToValueAtTime(to, t0 + dur);
      const g = c.createGain(); g.gain.setValueAtTime(0.12, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      src.connect(f); f.connect(g); g.connect(master); src.start(t0);
    }
    const SOUNDS = {
      click: ["ui", () => tone(440, 0.08, { to: 300, vol: 0.18 })],
      hover: ["ui", () => tone(880, 0.03, { type: "sine", vol: 0.06 })],
      open: ["ui", () => noise(0.15, 400, 3000)],
      close: ["ui", () => noise(0.15, 3000, 400)],
      on: ["ui", () => { tone(440, 0.05, { vol: 0.15 }); tone(660, 0.06, { vol: 0.15, delay: 0.05 }); }],
      off: ["ui", () => { tone(660, 0.05, { vol: 0.15 }); tone(440, 0.06, { vol: 0.15, delay: 0.05 }); }],
      error: ["ui", () => tone(220, 0.2, { type: "sawtooth", to: 110, vol: 0.15 })],
      score: ["sfx", () => tone(1200, 0.08, { type: "sine", vol: 0.2 })],
      coin: ["sfx", () => { tone(988, 0.08, { vol: 0.2 }); tone(1319, 0.3, { vol: 0.2, delay: 0.08 }); }],
      highscore: ["sfx", () => [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.14, { vol: 0.2, delay: i * 0.11 }))],
      life: ["sfx", () => tone(660, 0.25, { to: 160, vol: 0.2 })],
      gameover: ["sfx", () => [392, 311, 233].forEach((f, i) => tone(f, 0.22, { type: "triangle", vol: 0.28, delay: i * 0.2 }))],
      win: ["sfx", () => [523, 659, 784, 1047, 784, 1047].forEach((f, i) => tone(f, 0.12, { vol: 0.2, delay: i * 0.09 }))],
      level: ["sfx", () => [392, 523, 659, 784].forEach((f, i) => tone(f, 0.1, { vol: 0.2, delay: i * 0.08 }))],
      power: ["sfx", () => [784, 988, 1319].forEach((f, i) => tone(f, 0.07, { type: "sine", vol: 0.2, delay: i * 0.05 }))],
      achievement: ["sfx", () => {
        [659, 880, 1319].forEach((f, i) => tone(f, 0.16, { vol: 0.2, delay: i * 0.1 }));
        tone(2400, 0.5, { type: "sine", to: 4200, vol: 0.05, delay: 0.3 });
      }],
    };
    function play(name) {
      const s = SOUNDS[name];
      if (!s || !ctx || settings.muted) return;
      if (s[0] === "ui" && !settings.ui) return;
      if (s[0] === "sfx" && !settings.sfx) return;
      try { s[1](); } catch (e) { /* ignore */ }
    }
    // Hub music: a very quiet chiptune arpeggio loop.
    const BAR = [[262, 330, 392, 494], [220, 262, 330, 392], [175, 220, 262, 330], [196, 247, 294, 392]];
    function startMusic() {
      if (musicOn || !settings.music || settings.muted) return;
      const c = ensure(); if (!c || c.state !== "running") return;
      musicOn = true;
      let step = 0;
      const tick = () => {
        if (!musicOn) return;
        if (!document.hidden && settings.music && !settings.muted) {
          const chord = BAR[Math.floor(step / 8) % BAR.length];
          tone(chord[step % 4] * (step % 8 < 4 ? 1 : 2), 0.16, { type: "triangle", vol: 0.09, bus: musicGain });
          if (step % 8 === 0) tone(chord[0] / 2, 0.5, { type: "triangle", vol: 0.12, bus: musicGain });
        }
        step++;
        musicTimer = setTimeout(tick, 190);
      };
      tick();
    }
    function stopMusic() { musicOn = false; clearTimeout(musicTimer); }
    return { play, applyVolume, startMusic, stopMusic, unlock, ensure, ctx: () => ctx };
  })();

  // UI sounds on buttons / cards (delegated).
  let lastHover = 0;
  document.addEventListener("click", (e) => {
    const el = e.target.closest("button, .btn, .game-card, .daily-card, .nav-link, .cat-chip");
    if (el && !el.disabled) audio.play("click");
  }, true);
  document.addEventListener("pointerover", (e) => {
    const el = e.target.closest(".game-card, .btn, .daily-card");
    if (!el || el.contains(e.relatedTarget)) return;
    const now = performance.now();
    if (now - lastHover > 90) { lastHover = now; audio.play("hover"); }
  });

  // ------------------------------------------------------------------
  // Toasts
  // ------------------------------------------------------------------
  function toast(o) {
    const box = $("#toasts"); if (!box) return null;
    const type = o.type || "info";
    const el = document.createElement("div");
    el.className = "toast " + type;
    el.setAttribute("role", type === "danger" ? "alert" : "status");
    el.innerHTML = `${icon(o.icon || (type === "success" ? "check" : type === "danger" ? "warning" : type === "warning" ? "warning" : "info"))}
      <div>${o.kicker ? `<div class="t-kicker">${esc(o.kicker)}</div>` : ""}<div class="t-title">${esc(o.title || "")}</div>${o.msg ? `<div class="t-msg">${esc(o.msg)}</div>` : ""}</div>
      <button class="icon-btn t-close" type="button" aria-label="Dismiss">${icon("x")}</button>`;
    let timeout = o.timeout || (type === "success" ? 3000 : type === "danger" ? 7000 : 5000);
    let timer = null, left = timeout, started = Date.now();
    const close = () => {
      clearTimeout(timer);
      if (REDUCED()) { el.remove(); return; }
      el.classList.add("leaving");
      setTimeout(() => el.remove(), 220);
    };
    const arm = () => { started = Date.now(); timer = setTimeout(close, left); };
    el.addEventListener("mouseenter", () => { clearTimeout(timer); left = Math.max(1200, left - (Date.now() - started)); });
    el.addEventListener("mouseleave", arm);
    el.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } });
    el.querySelector(".t-close").addEventListener("click", close);
    box.appendChild(el);
    while (box.children.length > 5) box.firstElementChild.remove();
    arm();
    return { close, el };
  }
  function sparkle(el) {
    if (REDUCED()) return;
    for (let i = 0; i < 14; i++) {
      const s = document.createElement("i");
      s.className = "sparkle";
      s.style.left = 20 + Math.random() * 40 + "px";
      s.style.top = 20 + Math.random() * 40 + "px";
      s.style.setProperty("--dx", (Math.random() * 160 - 40).toFixed(0) + "px");
      s.style.setProperty("--dy", (Math.random() * 80 - 40).toFixed(0) + "px");
      s.style.background = ["#FFE800", "#FF3EB5", "#00E5FF", "#39FF14"][i % 4];
      el.appendChild(s);
      setTimeout(() => s.remove(), 950);
    }
  }

  // ------------------------------------------------------------------
  // Modals
  // ------------------------------------------------------------------
  function modal(o) {
    const prevFocus = document.activeElement;
    const back = document.createElement("div");
    back.className = "modal-backdrop";
    const dlg = document.createElement("div");
    dlg.className = "modal" + (o.danger ? " danger" : "") + (o.small ? " sm" : "");
    dlg.setAttribute("role", o.danger ? "alertdialog" : "dialog");
    dlg.setAttribute("aria-modal", "true");
    const tid = "m" + Math.random().toString(36).slice(2, 8);
    dlg.setAttribute("aria-labelledby", tid);
    dlg.innerHTML = `<h2 class="modal-title glow" id="${tid}">${esc(o.title || "")}</h2>
      <button class="icon-btn modal-close" type="button" aria-label="Close">${icon("x")}</button>
      <div class="modal-body"></div><div class="modal-actions"></div>`;
    const body = dlg.querySelector(".modal-body");
    if (o.node) body.appendChild(o.node); else body.innerHTML = o.html || "";
    const actions = dlg.querySelector(".modal-actions");
    let resolveFn;
    const result = new Promise((r) => (resolveFn = r));
    const dismissable = o.dismissable !== false;
    function close(value) {
      document.removeEventListener("keydown", onKey, true);
      back.remove();
      audio.play("close");
      if (prevFocus && prevFocus.focus) try { prevFocus.focus(); } catch (e) { /* ignore */ }
      resolveFn(value);
    }
    (o.actions || [{ label: "OK", variant: "primary", value: true }]).forEach((a) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn btn-" + (a.variant || "secondary");
      b.innerHTML = (a.icon ? icon(a.icon) : "") + esc(a.label);
      b.addEventListener("click", async () => {
        if (a.onClick) {
          b.disabled = true;
          const r = await a.onClick(dlg);
          b.disabled = false;
          if (r === false) return;
          close(r === undefined ? a.value : r);
        } else close(a.value);
      });
      if (a.autofocus) setTimeout(() => b.focus(), 30);
      actions.appendChild(b);
    });
    dlg.querySelector(".modal-close").addEventListener("click", () => close(undefined));
    back.addEventListener("mousedown", (e) => { if (e.target === back && dismissable) close(undefined); });
    function onKey(e) {
      if (e.key === "Escape" && dismissable) { e.stopPropagation(); e.preventDefault(); close(undefined); }
      if (e.key === "Tab") {
        const f = $$("button, a[href], input, select, textarea, [tabindex]:not([tabindex='-1'])", dlg).filter((x) => !x.disabled && x.offsetParent !== null);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }
    document.addEventListener("keydown", onKey, true);
    back.appendChild(dlg);
    document.body.appendChild(back);
    audio.play("open");
    setTimeout(() => {
      const first = dlg.querySelector("input, select, textarea") || actions.querySelector(".btn-primary, .btn-danger") || dlg.querySelector(".modal-close");
      if (first && !(o.actions || []).some((a) => a.autofocus)) first.focus();
      if (o.onOpen) o.onOpen(dlg);
    }, 20);
    return { close, el: dlg, result };
  }
  function confirmBox(title, html, opts) {
    opts = opts || {};
    return modal({
      title, html, danger: opts.danger, small: true,
      actions: [
        { label: opts.cancel || "CANCEL", variant: "ghost", value: false },
        { label: opts.ok || "OK", variant: opts.danger ? "danger" : "primary", value: true },
      ],
    }).result.then((v) => v === true);
  }

  // ------------------------------------------------------------------
  // Stats + streaks
  // ------------------------------------------------------------------
  const STATS_KEY = "gg:stats:v1";
  function blankStats() { return { v: 1, games: {}, days: [], sessions: 0, longestSession: 0, longestStreak: 0, log: [] }; }
  let stats = Object.assign(blankStats(), store.get(STATS_KEY, {}));

  function saveStats() { store.set(STATS_KEY, stats); pushStats(); }
  const pushStats = debounce(() => {
    if (!LOGGED_IN) return;
    const copy = Object.assign({}, stats); delete copy.log;
    api("PUT", "/api/stats", { stats: copy }, { quiet: true });
  }, 8000);

  function currentStreak() {
    const set = new Set(stats.days);
    let k = dayKey();
    if (!set.has(k)) k = addDays(k, -1);
    let n = 0;
    while (set.has(k)) { n++; k = addDays(k, -1); }
    return n;
  }
  function gameStats(slug) { return stats.games[slug] || null; }
  function totalSeconds() { return Object.values(stats.games).reduce((a, g) => a + (g.seconds || 0), 0); }
  function markDay() {
    const k = dayKey();
    if (!stats.days.includes(k)) {
      stats.days.push(k);
      stats.days = stats.days.slice(-400);
    }
    stats.longestStreak = Math.max(stats.longestStreak || 0, currentStreak());
  }

  // A play session, driven by the game page.
  function startSession(slug) {
    const g = (stats.games[slug] = stats.games[slug] || { plays: 0, seconds: 0, wins: 0, losses: 0, first: Date.now() });
    g.plays = (g.plays || 0) + 1;
    g.last = Date.now();
    stats.sessions = (stats.sessions || 0) + 1;
    markDay();
    const session = { slug, start: Date.now(), seconds: 0, outcome: null, score: null };
    stats.log = (stats.log || []).concat([{ g: slug, t: session.start, d: 0, o: null }]).slice(-50);
    saveStats();
    ach.checkGame(slug);
    ach.checkSite({ live: true });
    return session;
  }
  function tickSession(session, sec) {
    if (!session || sec <= 0) return;
    const g = stats.games[session.slug];
    if (!g) return;
    session.seconds += sec;
    g.seconds = (g.seconds || 0) + sec;
    g.last = Date.now();
    stats.longestSession = Math.max(stats.longestSession || 0, Math.round(session.seconds));
    const entry = stats.log[stats.log.length - 1];
    if (entry && entry.t === session.start) entry.d = Math.round(session.seconds);
    markDay();
  }
  function recordOutcome(session, outcome) {
    const g = session && stats.games[session.slug];
    if (!g) return;
    if (outcome === "win") g.wins = (g.wins || 0) + 1;
    if (outcome === "lose") g.losses = (g.losses || 0) + 1;
    session.outcome = outcome;
    const entry = stats.log[stats.log.length - 1];
    if (entry && entry.t === session.start) entry.o = outcome;
    saveStats();
    ach.checkGame(session.slug);
  }
  function endSession(session, keepalive) {
    if (!session || session.ended) return;
    session.ended = true;
    saveStats();
    if (LOGGED_IN && session.seconds >= 3) {
      api("POST", "/api/plays", {
        gameSlug: session.slug, startedAt: session.start, endedAt: session.start + session.seconds * 1000,
        outcome: session.outcome, finalScore: session.score,
      }, { keepalive, quiet: true, retries: 0 });
    }
    if (keepalive && LOGGED_IN) {
      const copy = Object.assign({}, stats); delete copy.log;
      api("PUT", "/api/stats", { stats: copy }, { keepalive: true, quiet: true, retries: 0 });
    }
  }

  // ------------------------------------------------------------------
  // Achievements
  // ------------------------------------------------------------------
  const ach = (function () {
    let unlocked = store.get("gg:ach:v1", {}) || {};
    const pending = new Set(store.get("gg:ach:pending", []));

    function persist() { store.set("gg:ach:v1", unlocked); store.set("gg:ach:pending", Array.from(pending)); }
    function has(id) { return !!unlocked[id]; }

    function maxDeep(v) {
      let m = -Infinity;
      (function walk(x) {
        if (typeof x === "number") { if (x > m) m = x; }
        else if (Array.isArray(x)) x.forEach(walk);
        else if (x && typeof x === "object") Object.values(x).forEach(walk);
      })(v);
      return m === -Infinity ? undefined : m;
    }
    function getPath(obj, path) {
      let cur = obj;
      for (const seg of path.split(".")) {
        if (cur == null) return undefined;
        if (seg === "$max") return maxDeep(cur);
        if (seg === "$size") return typeof cur === "object" ? Object.keys(cur).length : 0;
        if (seg === "length") {
          if (Array.isArray(cur) || typeof cur === "string") return cur.length;
          return typeof cur === "object" ? Object.keys(cur).length : undefined;
        }
        cur = cur[seg];
      }
      return cur;
    }
    function cmp(val, op, v) {
      if (op === "exists") return (val !== undefined && val !== null) === !!v;
      if (typeof val !== "number" || !isFinite(val)) return false;
      switch (op) {
        case ">=": return val >= v;
        case "<=": return val <= v;
        case ">": return val > v;
        case "<": return val < v;
        case "==": return val === v;
      }
      return false;
    }
    // Progress toward a rule, 0..1 (used by the ticker and profile bars).
    function progress(rule, ctx) {
      const t = rule.t;
      if (t === "save") {
        const val = getPath(ctx.save, rule.path);
        if (rule.op === ">=" && typeof val === "number") return { cur: val, need: rule.v };
        return null;
      }
      if (t === "sum") return { cur: rule.paths.reduce((a, p) => a + (Number(getPath(ctx.save, p)) || 0), 0), need: rule.v };
      if (t === "plays") return { cur: (ctx.gs && ctx.gs.plays) || 0, need: rule.n };
      if (t === "time") return { cur: (ctx.gs && ctx.gs.seconds) || 0, need: rule.n, time: true };
      if (t === "event") return { cur: (ctx.gs && ctx.gs[rule.e === "win" ? "wins" : "losses"]) || 0, need: rule.n };
      if (t === "distinct") return { cur: playedCount(), need: rule.n };
      if (t === "distinct_all") return { cur: trackedPlayed(), need: trackedTotal() };
      if (t === "streak") return { cur: Math.max(stats.longestStreak || 0, currentStreak()), need: rule.n };
      if (t === "session") return { cur: stats.longestSession || 0, need: rule.n, time: true };
      if (t === "total_time") return { cur: totalSeconds(), need: rule.n, time: true };
      if (t === "ach_games") return { cur: achGames(), need: rule.n };
      if (t === "ach_count") return { cur: Object.keys(unlocked).filter((k) => DEF_BY_ID[k]).length, need: rule.n };
      if (t === "perfect_games") return { cur: perfectGames(), need: rule.n };
      if (t === "game_time") { const g = stats.games[rule.game]; return { cur: (g && g.seconds) || 0, need: rule.n, time: true }; }
      return null;
    }
    function test(rule, ctx) {
      switch (rule.t) {
        case "save": return ctx.save != null && cmp(getPath(ctx.save, rule.path), rule.op, rule.v);
        case "any": return rule.rules.some((r) => test(r, ctx));
        case "all": return rule.rules.every((r) => test(r, ctx));
        case "hour": { if (!ctx.live) return false; const h = new Date().getHours(); return h >= rule.from && h < rule.to; }
        case "minute": { if (!ctx.live) return false; const d = new Date(); return d.getHours() === rule.h && d.getMinutes() === rule.m; }
        case "custom": return false;
        case "sum": if (ctx.save == null) return false; // falls through
        default: {
          const p = progress(rule, ctx);
          return !!p && p.need > 0 && p.cur >= p.need;
        }
      }
    }
    function playedCount() { return Object.values(stats.games).filter((g) => g.plays > 0).length; }
    function trackedTotal() { return GAMES.filter((g) => g.tracked).length; }
    function trackedPlayed() { return GAMES.filter((g) => g.tracked && stats.games[g.slug] && stats.games[g.slug].plays > 0).length; }
    function achGames() {
      const s = new Set();
      Object.keys(unlocked).forEach((id) => { const d = DEF_BY_ID[id]; if (d && d.game) s.add(d.game); });
      return s.size;
    }
    function perfectGames() {
      let n = 0;
      Object.keys(DEFS_BY_GAME).forEach((slug) => { if (DEFS_BY_GAME[slug].every((a) => unlocked[a.id])) n++; });
      return n;
    }
    function ctxFor(slug, save) {
      const g = BY_SLUG[slug];
      return { save: save !== undefined ? save : g ? readSave(g.dir) : null, gs: stats.games[slug] || null };
    }

    // Toast queue: 500 ms after the trigger, then one per second.
    const queue = [];
    let showing = false;
    function pump() {
      if (showing || !queue.length) return;
      showing = true;
      const def = queue.shift();
      const g = def.game && BY_SLUG[def.game];
      const t = toast({
        type: "achievement", kicker: def.secret || def.kind === "secret" ? "Secret achievement" : "Achievement unlocked",
        title: def.name, msg: (g ? g.title + ": " : "") + def.desc, icon: def.icon || "trophy", timeout: 5000,
      });
      if (t) sparkle(t.el);
      audio.play("achievement");
      const live = $("#live-assertive");
      if (live) live.textContent = "Achievement unlocked: " + def.name;
      document.dispatchEvent(new CustomEvent("gg:achievement", { detail: def }));
      setTimeout(() => { showing = false; pump(); }, 1000);
    }

    function unlock(id, opts) {
      opts = opts || {};
      const def = DEF_BY_ID[id];
      if (!def || unlocked[id]) return false;
      unlocked[id] = opts.at || Date.now();
      pending.add(id);
      persist();
      if (!opts.silent) {
        queue.push(def);
        setTimeout(pump, showing ? 0 : 500);
      }
      syncSoon();
      if (!opts.noMeta) setTimeout(() => checkSite({}), 50);
      document.dispatchEvent(new CustomEvent("gg:unlocked", { detail: { id, def } }));
      return true;
    }
    function checkGame(slug, save, opts) {
      const defs = DEFS_BY_GAME[slug];
      if (!defs) return 0;
      const ctx = ctxFor(slug, save);
      let n = 0;
      defs.forEach((a) => {
        if (!unlocked[a.id] && a.rule.t !== "custom" && test(a.rule, ctx)) { if (unlock(a.id, Object.assign({ noMeta: true }, opts))) n++; }
      });
      if (n) setTimeout(() => checkSite({}), 60);
      return n;
    }
    function checkSite(ctx, opts) {
      let n = 0;
      DEFS.forEach((a) => {
        if (a.game || unlocked[a.id] || a.rule.t === "custom") return;
        if (test(a.rule, ctx || {})) { if (unlock(a.id, Object.assign({ noMeta: true }, opts))) n++; }
      });
      if (n) setTimeout(() => checkSite({}, opts), 60);
      return n;
    }
    function checkAll(opts) {
      let n = 0;
      GAMES.forEach((g) => { if (g.tracked) n += checkGame(g.slug, undefined, opts); });
      n += checkSite({}, opts);
      return n;
    }
    // Custom unlock from a game iframe: "<game>.<key>" must be a custom rule.
    function unlockCustom(slug, key) {
      const id = slug + "." + key;
      const def = DEF_BY_ID[id];
      if (!def || def.rule.t !== "custom") return false;
      return unlock(id);
    }

    const syncSoon = debounce(sync, 1500);
    async function sync() {
      if (!LOGGED_IN || !pending.size) return;
      const payload = {};
      pending.forEach((id) => { if (unlocked[id]) payload[id] = unlocked[id]; });
      const r = await api("POST", "/api/achievements/unlock", { unlocked: payload }, { quiet: true });
      if (r.ok) { Object.keys(payload).forEach((id) => pending.delete(id)); persist(); }
    }
    function mergeServer(serverMap) {
      if (!serverMap) return;
      let changed = false;
      Object.keys(serverMap).forEach((id) => {
        if (!DEF_BY_ID[id]) return;
        if (!unlocked[id] || serverMap[id] < unlocked[id]) { unlocked[id] = serverMap[id]; changed = true; }
        pending.delete(id);
      });
      Object.keys(unlocked).forEach((id) => { if (!serverMap[id]) pending.add(id); });
      if (changed) persist();
    }
    function count() { return Object.keys(unlocked).filter((k) => DEF_BY_ID[k]).length; }
    function forGame(slug) { return DEFS_BY_GAME[slug] || []; }
    function reset(ids) { ids.forEach((id) => delete unlocked[id]); persist(); }
    return {
      unlock, unlockCustom, has, checkGame, checkSite, checkAll, sync, mergeServer, progress, ctxFor, count, forGame,
      all: () => unlocked, defs: DEFS, byId: DEF_BY_ID, total: DEFS.length, reset, getPath,
      replaceAll(map) { unlocked = map || {}; pending.clear(); Object.keys(unlocked).forEach((k) => pending.add(k)); persist(); },
    };
  })();

  // ------------------------------------------------------------------
  // Cloud saves (logged-in users)
  // ------------------------------------------------------------------
  const cloud = (function () {
    const metaKey = (dir) => "gg:savemeta:" + dir;
    function meta(dir) { return store.get(metaKey(dir), { v: null, dirty: false, t: 0 }); }
    function setMeta(dir, m) { store.set(metaKey(dir), m); }
    function markDirty(dir) { const m = meta(dir); m.dirty = true; m.t = Date.now(); setMeta(dir, m); }
    async function push(dir, opts) {
      opts = opts || {};
      if (!LOGGED_IN) return { ok: false };
      const data = store.raw("gg:save:" + dir);
      if (data == null) return { ok: false };
      const m = meta(dir);
      const r = await api("PUT", `/api/saves/${encodeURIComponent(dir)}/auto`, { data, base: m.v, force: !!opts.force },
        { keepalive: !!opts.keepalive, quiet: true, retries: 1 });
      if (r.ok) { setMeta(dir, { v: r.version, dirty: false, t: Date.now() }); }
      else if (r.status !== 409 && !opts.keepalive && !opts.silent) {
        toast({ type: "warning", title: "CLOUD SAVE", msg: "Couldn't save to cloud. Your progress is still saved on this device.", icon: "cloud" });
      }
      return r;
    }
    async function fetchSave(dir) {
      const r = await api("GET", `/api/saves/${encodeURIComponent(dir)}/auto`, undefined, { quiet: true, retries: 1 });
      return r.ok ? r.save : undefined;
    }
    function adopt(dir, save) {
      store.setRaw("gg:save:" + dir, save.data);
      setMeta(dir, { v: save.version, dirty: false, t: Date.now() });
    }
    // Before a game launches: reconcile local and cloud. Resolves to
    // "local" | "cloud" | "cancel".
    async function reconcile(dir, title) {
      if (!LOGGED_IN) return "local";
      const server = await Promise.race([fetchSave(dir), new Promise((r) => setTimeout(() => r(undefined), 5000))]);
      if (server === undefined) return "local"; // offline: play local
      const m = meta(dir);
      const local = store.raw("gg:save:" + dir);
      if (!server) { if (local != null) push(dir, { silent: true }); return "local"; }
      if (local == null) { adopt(dir, server); return "cloud"; }
      if (server.version === m.v) { if (m.dirty) push(dir, { silent: true }); return "local"; }
      if (server.data === local) { setMeta(dir, { v: server.version, dirty: false, t: Date.now() }); return "local"; }
      if (!m.dirty && m.v != null) { adopt(dir, server); toast({ type: "info", title: "CLOUD SAVE", msg: "Loaded your newer save from the cloud.", icon: "cloud", timeout: 3500 }); return "cloud"; }
      const when = new Date(server.updated_at * 1000).toLocaleString();
      const choice = await modal({
        title: "CLOUD SAVE IS NEWER",
        html: `<p>Your <strong>${esc(title)}</strong> save in the cloud (from ${esc(when)}) is different from the one on this device. Which one do you want to keep?</p>`,
        dismissable: false,
        actions: [
          { label: "CANCEL", variant: "ghost", value: "cancel" },
          { label: "KEEP LOCAL", variant: "secondary", value: "local" },
          { label: "LOAD CLOUD", variant: "primary", value: "cloud", autofocus: true },
        ],
      }).result;
      if (choice === "cloud") { adopt(dir, server); return "cloud"; }
      if (choice === "local") { setMeta(dir, { v: server.version, dirty: true, t: Date.now() }); push(dir, { silent: true }); return "local"; }
      return "cancel";
    }
    // After logging in: upload local saves the cloud doesn't have yet.
    async function pushAllNew() {
      const dirs = store.keys().filter((k) => k.startsWith("gg:save:")).map((k) => k.slice(8));
      for (const dir of dirs) {
        if (!BY_DIR[dir] && dir !== "_site") continue;
        const m = meta(dir);
        if (m.v == null) { const r = await push(dir, { silent: true }); if (r.status === 409) { m.dirty = true; setMeta(dir, m); } }
      }
    }
    return { push, reconcile, markDirty, meta, pushAllNew, fetchSave };
  })();

  // ------------------------------------------------------------------
  // Logged-in bootstrap: merge server state with this device.
  // ------------------------------------------------------------------
  function mergeStatsFromServer(s) {
    if (!s || !s.games) return;
    Object.keys(s.games).forEach((slug) => {
      const a = stats.games[slug] || {}, b = s.games[slug] || {};
      const m = {};
      ["plays", "seconds", "wins", "losses", "last", "best"].forEach((k) => {
        const nums = [a[k], b[k]].filter((x) => typeof x === "number");
        if (nums.length) m[k] = Math.max.apply(null, nums);
      });
      const firsts = [a.first, b.first].filter((x) => typeof x === "number");
      if (firsts.length) m.first = Math.min.apply(null, firsts);
      stats.games[slug] = m;
    });
    stats.days = Array.from(new Set([].concat(stats.days || [], s.days || []))).sort().slice(-400);
    ["longestSession", "longestStreak", "sessions"].forEach((k) => {
      stats[k] = Math.max(stats[k] || 0, s[k] || 0);
    });
    store.set(STATS_KEY, stats);
  }
  if (LOGGED_IN) {
    const justIn = store.get("gg:justLoggedIn", false);
    const server = PAGE.settings || {};
    if (justIn) {
      store.del("gg:justLoggedIn");
      if (hadLocalSettings) { settings._t = Date.now(); store.set("gg:settings:v1", settings); api("PUT", "/api/settings", { settings }, { quiet: true }); }
      else if (server && Object.keys(server).length) { settings = Object.assign({}, DEFAULTS, server); store.set("gg:settings:v1", settings); }
      setTimeout(() => cloud.pushAllNew(), 1500);
    } else if ((server._t || 0) > (settings._t || 0)) {
      settings = Object.assign({}, DEFAULTS, server); store.set("gg:settings:v1", settings);
    } else if ((settings._t || 0) > (server._t || 0)) {
      pushSettings();
    }
    mergeStatsFromServer(PAGE.stats);
    ach.mergeServer(PAGE.unlocked || {});
    pushStats();
    setTimeout(() => ach.sync(), 2000);
  }

  // ------------------------------------------------------------------
  // First run: count achievements already earned by past play, quietly.
  // ------------------------------------------------------------------
  function seedAchievements() {
    if (store.get("gg:ach:seeded", false)) { ach.checkAll(); return; }
    const n = ach.checkAll({ silent: true });
    store.set("gg:ach:seeded", true);
    if (n > 0) {
      setTimeout(() => toast({
        type: "achievement", kicker: "Welcome back", title: `${n} ACHIEVEMENT${n === 1 ? "" : "S"} UNLOCKED`,
        msg: "You already earned these from games you played before. See them on your profile.", icon: "trophy", timeout: 7000,
      }), 900);
    }
  }

  // ------------------------------------------------------------------
  // Navigation chrome: hamburger, date, scroll rows, shutter
  // ------------------------------------------------------------------
  function initChrome() {
    const ham = $('[data-action="menu"]'), nav = $("#mobile-nav");
    if (ham && nav) {
      ham.addEventListener("click", () => {
        const open = !nav.classList.contains("open");
        nav.classList.toggle("open", open);
        ham.setAttribute("aria-expanded", String(open));
        ham.innerHTML = icon(open ? "x" : "menu");
      });
    }
    const dt = $("#today-date");
    if (dt) {
      const d = new Date();
      dt.textContent = d.toLocaleDateString("en-GB", { weekday: "short", day: "2-digit", month: "short", year: "numeric" }).replace(/,/g, "").toUpperCase();
    }
    $$(".scroll-row").forEach(initScrollRow);
    $$('[data-action="shortcuts"]').forEach((b) => b.addEventListener("click", showShortcuts));

    // Shutter open on load after a shutter close elsewhere.
    const sh = $("#shutter");
    if (sh && sessionStorage.getItem("gg:shutter") === "1" && !REDUCED()) {
      sessionStorage.removeItem("gg:shutter");
      sh.classList.add("closed");
      requestAnimationFrame(() => requestAnimationFrame(() => { sh.classList.remove("closed"); }));
    }
  }
  function initScrollRow(row) {
    const track = row.querySelector(".scroll-track");
    if (!track) return;
    const upd = () => {
      row.classList.toggle("at-start", track.scrollLeft < 8);
      row.classList.toggle("at-end", track.scrollLeft + track.clientWidth >= track.scrollWidth - 8);
    };
    track.addEventListener("scroll", upd, { passive: true });
    window.addEventListener("resize", upd);
    const step = () => Math.max(200, track.clientWidth * 0.8);
    const n = row.querySelector(".scroll-arrow.next"), p = row.querySelector(".scroll-arrow.prev");
    if (n) n.addEventListener("click", () => track.scrollBy({ left: step(), behavior: REDUCED() ? "auto" : "smooth" }));
    if (p) p.addEventListener("click", () => track.scrollBy({ left: -step(), behavior: REDUCED() ? "auto" : "smooth" }));
    upd();
    row._update = upd;
  }
  function shutterTo(href) {
    const sh = $("#shutter");
    if (!sh || REDUCED()) { location.href = href; return; }
    sh.classList.add("closed");
    sessionStorage.setItem("gg:shutter", "1");
    setTimeout(() => { location.href = href; }, 210);
  }

  // ------------------------------------------------------------------
  // Keyboard shortcuts + Konami
  // ------------------------------------------------------------------
  const SHORTCUTS = [
    ["/", "Focus search on All Games"], ["?", "Open this game's tutorial"], ["g h", "Go to the Hub"],
    ["g g", "Go to All Games"], ["g p", "Go to your Profile"], ["g s", "Go to Settings"], ["m", "Toggle mute"],
    ["f", "Fullscreen the current game"], ["Esc", "Pause a game / close a dialog"],
  ];
  function showShortcuts() {
    const rows = SHORTCUTS.map(([k, d]) => `<tr><td>${k.split(" ").map((x) => `<kbd>${esc(x)}</kbd>`).join(" then ")}</td><td>${esc(d)}</td></tr>`).join("");
    modal({ title: "KEYBOARD SHORTCUTS", html: `<table class="kbd-table">${rows}</table>`, actions: [{ label: "GOT IT", variant: "primary" }] });
  }
  const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
  let konamiPos = 0, gPending = 0;
  function konamiStep(key) {
    const k = key.length === 1 ? key.toLowerCase() : key;
    if (k === KONAMI[konamiPos]) {
      konamiPos++;
      if (konamiPos === KONAMI.length) { konamiPos = 0; return true; }
    } else konamiPos = k === KONAMI[0] ? 1 : 0;
    return false;
  }
  document.addEventListener("keydown", (e) => {
    if (document.body.classList.contains("page-play") && konamiStep(e.key)) {
      ach.unlock("secret.konami");
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    const typing = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
    if (typing || document.querySelector(".modal-backdrop")) return;
    const k = e.key;
    if (gPending && Date.now() - gPending < 1200) {
      gPending = 0;
      const to = { h: "/", g: "/games", p: "/profile", s: "/settings" }[k.toLowerCase()];
      if (to) { e.preventDefault(); shutterTo(to); return; }
    }
    if (k === "g") { gPending = Date.now(); return; }
    if (k === "/") {
      const s = $("#search");
      if (s) { e.preventDefault(); s.focus(); s.select(); }
      return;
    }
    if (k === "m" || k === "M") { setSetting("muted", !settings.muted); toast({ type: "info", title: settings.muted ? "MUTED" : "SOUND ON", icon: settings.muted ? "mute" : "speaker", timeout: 1500 }); return; }
    if (k === "?") {
      if (!document.body.classList.contains("page-play")) { e.preventDefault(); showShortcuts(); }
    }
  });

  // ------------------------------------------------------------------
  // "What's new" popup: once per device per version, not over a game.
  // ------------------------------------------------------------------
  function whatsNew() {
    const key = "gg:update:seen";
    const seen = store.raw(key);
    if (seen === PAGE.version) return;
    if (document.body.classList.contains("page-play") || document.body.classList.contains("page-auth")) return;
    const tpl = $("#whats-new-tpl");
    if (!tpl) return;
    setTimeout(() => {
      store.setRaw(key, PAGE.version);
      modal({
        title: "WHAT'S NEW", node: tpl.content.cloneNode(true),
        actions: [{ label: "FULL CHANGELOG", variant: "ghost", onClick: () => { location.href = "/changelog"; } }, { label: "LET'S PLAY", variant: "primary", autofocus: true }],
      });
    }, 700);
  }

  // ------------------------------------------------------------------
  // Boot
  // ------------------------------------------------------------------
  applySettings();
  initChrome();
  seedAchievements();
  whatsNew();
  document.addEventListener("visibilitychange", () => { if (document.hidden) store.set(STATS_KEY, stats); });

  window.Galaxy = {
    PAGE, DATA, GAMES, BY_SLUG, BY_DIR, LOGGED_IN, store, esc, icon, dayKey, addDays, fmtDuration, fmtNum, timeAgo,
    debounce, api, readSave,
    settings: () => settings, setSetting, DEFAULTS, applySettings,
    audio, toast, sparkle, modal, confirm: confirmBox,
    stats: () => stats, saveStats, currentStreak, gameStats, totalSeconds, startSession, tickSession, recordOutcome, endSession,
    setStats(s) { stats = Object.assign(blankStats(), s || {}); store.set(STATS_KEY, stats); },
    ach, cloud, shutterTo, showShortcuts, initScrollRow, konamiStep,
  };
  document.dispatchEvent(new CustomEvent("gg:ready"));
})();
