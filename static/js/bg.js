/* Retro-arcade background: a twinkling three-layer starfield plus slowly
   drifting 16x16 pixel sprites. One fixed 2D canvas, ~30 fps, paused while
   the tab is hidden. Setting "bg": full | reduced | off (off = still stars). */
(function () {
  "use strict";
  const canvas = document.getElementById("bg-canvas");
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d", { alpha: true });
  canvas.style.imageRendering = "pixelated";

  const PAL = {
    w: "#FFFFFF", k: "#0B0F1E", b: "#1E3A8A", y: "#FFE800", o: "#FB6A3C", c: "#00E5FF", r: "#FF3131",
    g: "#39FF14", d: "#15803D", p: "#8478E6", l: "#E7D8C0", m: "#64748B", s: "#CBD5E1", n: "#FF3EB5",
  };
  const ART = {
    ghost: [
      "................", "......####......", "....########....", "...##########...", "..##ww####ww##..",
      "..#wwww##wwww#..", "..#wwbb##wwbb#..", ".##wwbb##wwbb##.", ".###ww####ww###.", ".##############.",
      ".##############.", ".##############.", ".##############.", ".##.###..###.##.", ".#...##..##...#.", "................",
    ],
    heart: [
      "................", "................", "...##.....##....", "..####...####...", ".######.######..",
      ".#############..", ".#############..", ".#############..", "..###########...", "...#########....",
      "....#######.....", ".....#####......", "......###.......", ".......#........", "................", "................",
    ],
    star: [
      "................", ".......##.......", "......####......", "......####......", ".....######.....",
      "################", ".##############.", "..############..", "...##########...", "....########....",
      "....########....", "...####..####...", "...###....###...", "..###......###..", "..##........##..", "................",
    ],
    pill: [
      "................", "................", "................", "................", "................",
      "......####......", ".....######.....", "....########....", "....########....", ".....######.....",
      "......####......", "................", "................", "................", "................", "................",
    ],
    ufo: [
      "................", "................", "................", "................", "......cccc......",
      ".....cccccc.....", "....cccwcccc....", "..############..", ".##############.", "################",
      ".#y##y##y##y##y.", "..############..", "....########....", "................", "................", "................",
    ],
    coin: [
      "................", ".....oooooo.....", "...ooyyyyyyoo...", "..oyyyyyyyyyyo..", "..oyyyoooyyyyo..",
      ".oyyyyyoyyyyyyo.", ".oyyyyyoyyyyyyo.", ".oyyyyyoyyyyyyo.", ".oyyyyyoyyyyyyo.", ".oyyyyyoyyyyyyo.",
      ".oyyyyyoyyyyyyo.", "..oyyyoooyyyyo..", "..oyyyyyyyyyyo..", "...ooyyyyyyoo...", ".....oooooo.....", "................",
    ],
    bird: [
      "................", "................", "................", ".....######.....", "....##wwww##....",
      "...###wwwkw#....", "..####wwwww#o...", ".###########ooo.", ".##ww######oo...", ".#wwww#######...",
      ".##ww#######....", "..#########.....", "....#####.......", "................", "................", "................",
    ],
    snake: [
      "................", "................", "...dddddddddd...", "..dggggggggggd..", "..dgdggdggdggd..",
      "..dggggggggggd..", "..dggdggdggdgd..", "..dggggggggggd..", "..dgdggdggdggd..", "..dggggggggggd..",
      "..dggdggdggdgd..", "..dggggggggggd..", "...dddddddddd...", "................", "................", "................",
    ],
    rocket: [
      "................", ".......##.......", "......####......", "......#cc#......", ".....##cc##.....",
      ".....######.....", ".....######.....", ".....######.....", "....########....", "...##########...",
      "...##.####.##...", "...#..####..#...", "......o..o......", "......oyyo......", ".......yy.......", "................",
    ],
    pawn: [
      "................", "................", "......####......", ".....######.....", ".....######.....",
      "......####......", ".....######.....", "......####......", "......####......", ".....######.....",
      "....########....", "...##########...", "...##########...", "................", "................", "................",
    ],
    mushroom: [
      "................", ".....rrrrrr.....", "...rrwwrrrrrr...", "..rrwwwwrrwwrr..", ".rrrwwrrrrwwwrr.",
      ".rrrrrrrrrrwwrr.", ".rwwrrrrrrrrrrr.", ".rwwrrwwwwrrrrr.", ".rrrrrwwwwrrrrr.", "..rrrrrrrrrrrr..",
      ".....llllll.....", "....llkllkll....", "....llllllll....", "....llllllll....", ".....llllll.....", "................",
    ],
    cloud: [
      "................", "................", "................", "................", "......wwww......",
      "....wwwwwwww....", "...wwwwwwwwww...", ".wwwwwwwwwwwwww.", "wwwwwwwwwwwwwwww", "wwwwwwwwwwwwwwww",
      ".wwwwwwwwwwwwww.", "................", "................", "................", "................", "................",
    ],
  };
  // [art, main color] - ghosts come in four colors.
  const KINDS = [
    ["ghost", "#FF3EB5"], ["ghost", "#00E5FF"], ["ghost", "#FB6A3C"], ["ghost", "#FF3131"],
    ["heart", "#FF3131"], ["star", "#FFE800"], ["pill", "#FFFFFF"], ["ufo", "#94A3B8"], ["coin", null],
    ["bird", "#3B82F6"], ["snake", null], ["rocket", "#E8E9F0"], ["rocket", "#8478E6"], ["pawn", "#CBD5E1"],
    ["mushroom", null], ["cloud", null],
  ];

  const cache = {};
  function spriteCanvas(name, color) {
    const key = name + color;
    if (cache[key]) return cache[key];
    const c = document.createElement("canvas");
    c.width = 16; c.height = 16;
    const x = c.getContext("2d");
    ART[name].forEach((row, y) => {
      for (let i = 0; i < 16; i++) {
        const ch = row[i];
        if (ch === "." || ch === undefined) continue;
        x.fillStyle = ch === "#" ? color : PAL[ch] || color;
        x.fillRect(i, y, 1, 1);
      }
    });
    return (cache[key] = c);
  }

  let W = 0, H = 0, stars = [], sprites = [], mode = "full", light = false, running = false, last = 0, acc = 0, rafId = 0;
  const FRAME = 1000 / 30;

  function settings() { return (window.Galaxy && Galaxy.settings()) || {}; }
  function readMode() {
    const s = settings();
    let m = s.bg || "full";
    if (document.documentElement.dataset.motion === "reduced" && m === "full" && s.motion !== "full") m = "reduced";
    mode = m;
    light = document.documentElement.dataset.theme === "light";
  }

  function resize() {
    W = canvas.width = Math.ceil(window.innerWidth);
    H = canvas.height = Math.ceil(window.innerHeight);
    ctx.imageSmoothingEnabled = false;
    makeStars();
    if (mode === "off") drawStatic();
  }
  function makeStars() {
    stars = [];
    const n = Math.round(Math.min(200, (W * H) / 7000) || 120);
    for (let i = 0; i < n; i++) {
      const layer = i % 3;
      stars.push({
        x: Math.random() * W, y: Math.random() * H, layer,
        s: Math.random() < 0.25 ? 2 : 1, a: 0.2 + Math.random() * 0.8,
        period: 2000 + Math.random() * 3000, phase: Math.random() * Math.PI * 2,
        tint: Math.random() < 0.08 ? "#00E5FF" : Math.random() < 0.06 ? "#FFE800" : null,
      });
    }
  }
  function target() { return mode === "full" ? 20 : mode === "reduced" ? 10 : 0; }
  function spawn(initial) {
    const [art, color] = KINDS[(Math.random() * KINDS.length) | 0];
    const speed = (15 + Math.random() * 15) * (mode === "reduced" ? 0.5 : 1);
    const scale = Math.random() < 0.5 ? 2 : 3;
    const size = 16 * scale;
    const ang = (Math.random() * 0.8 - 0.4) + (Math.random() < 0.5 ? 0 : Math.PI);
    let vx = Math.cos(ang) * speed, vy = Math.sin(ang) * speed * 0.8 + (Math.random() * 10 - 5);
    let x, y;
    if (initial) { x = Math.random() * W; y = Math.random() * H; }
    else if (Math.abs(vx) > Math.abs(vy)) { x = vx > 0 ? -size : W + size; y = Math.random() * H; }
    else { y = vy > 0 ? -size : H + size; x = Math.random() * W; }
    sprites.push({
      img: spriteCanvas(art, color || "#FFFFFF"), art, x, y, vx, vy, size,
      rot: Math.random() * Math.PI * 2, vr: ((Math.random() * 5) / 60) * Math.PI * 2 * (Math.random() < 0.5 ? -1 : 1) * (mode === "reduced" ? 0.5 : 1),
      alpha: 0.25 + Math.random() * 0.25, t: Math.random() * 10,
    });
  }

  function drawStars(t, moving) {
    const base = light ? "#3B4263" : "#E8E9F0";
    for (const st of stars) {
      let a = st.a;
      if (moving) a *= 0.6 + 0.4 * Math.sin((t / st.period) * Math.PI * 2 + st.phase);
      ctx.globalAlpha = light ? a * 0.45 : a;
      ctx.fillStyle = st.tint || base;
      ctx.fillRect(st.x | 0, st.y | 0, st.s, st.s);
    }
    ctx.globalAlpha = 1;
  }
  function drawStatic() {
    ctx.clearRect(0, 0, W, H);
    drawStars(0, false);
  }

  function frame(now) {
    rafId = 0;
    if (!running) return;
    rafId = requestAnimationFrame(frame);
    if (!last) last = now;
    const dtms = now - last;
    acc += dtms;
    last = now;
    if (acc < FRAME) return;
    const dt = Math.min(acc, 100) / 1000;
    acc = 0;

    const speeds = mode === "reduced" ? [1, 2.5, 5] : [2, 5, 10];
    for (const st of stars) {
      st.x -= speeds[st.layer] * dt;
      if (st.x < -2) { st.x = W + 2; st.y = Math.random() * H; }
    }
    for (let i = sprites.length - 1; i >= 0; i--) {
      const s = sprites[i];
      s.x += s.vx * dt; s.y += s.vy * dt; s.rot += s.vr * dt; s.t += dt;
      const m = s.size * 1.5;
      if (s.x < -m || s.x > W + m || s.y < -m || s.y > H + m) sprites.splice(i, 1);
    }
    while (sprites.length < target()) spawn(false);
    while (sprites.length > target()) sprites.pop();

    ctx.clearRect(0, 0, W, H);
    drawStars(now, true);
    for (const s of sprites) {
      ctx.save();
      ctx.globalAlpha = light ? s.alpha * 0.55 : s.alpha;
      ctx.translate(s.x, s.y);
      ctx.rotate(s.rot);
      // Coins spin around their vertical axis.
      if (s.art === "coin") ctx.scale(Math.max(0.12, Math.abs(Math.cos(s.t * 3))), 1);
      ctx.drawImage(s.img, -s.size / 2, -s.size / 2, s.size, s.size);
      ctx.restore();
    }
  }

  function start() {
    if (running || mode === "off" || document.hidden) return;
    running = true; last = 0; acc = 0;
    rafId = requestAnimationFrame(frame);
  }
  function stop() { running = false; if (rafId) cancelAnimationFrame(rafId); rafId = 0; }

  function refresh() {
    const prev = mode;
    readMode();
    if (mode === "off") { stop(); sprites = []; drawStatic(); return; }
    if (prev !== mode) sprites = [];
    if (!sprites.length) for (let i = 0; i < target(); i++) spawn(true);
    start();
  }

  readMode();
  resize();
  refresh();
  window.addEventListener("resize", () => { resize(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); else refresh(); });
  document.addEventListener("gg:settings", refresh);
})();
